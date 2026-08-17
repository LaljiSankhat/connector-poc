from __future__ import annotations

from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.core.types import ProviderType
from src.providers.base import AttachmentSchema, BaseEmailProvider, EmailSchema, ThreadSchema
from src.mcp_connector.token_broker import TokenBroker
from src.providers.outlook.client import OutlookClient


class OutlookProvider(BaseEmailProvider):
    def __init__(self, session: AsyncSession, access_token: str | None = None) -> None:
        self.session = session
        self.broker = TokenBroker(session)
        self.access_token = access_token

    async def _get_client(self, user_id: str | None = None) -> OutlookClient:
        token = self.access_token
        if token and token.startswith("eyJ"):
            from jose import jwt
            from src.config import settings
            try:
                payload = jwt.decode(token, settings.CUSTOM_OAUTH_JWT_SECRET, algorithms=["HS256"])
                email = payload.get("email")
                if email:
                    user_id = email
                    token = None  # Force retrieve from broker using the email
            except Exception:
                pass

        if not token:
            if not user_id:
                raise ValueError("Either user_id or access_token must be provided")
            token = await self.broker.get_valid_access_token(user_id, ProviderType.OUTLOOK)
        return OutlookClient(token)


    async def list_emails(
        self, user_id: str | None = None, limit: int = 10, label: str | None = None
    ) -> list[EmailSchema]:
        client = await self._get_client(user_id)
        data = client.list_messages(max_results=limit, folder=label)
        messages = data.get("value", [])
        return [self._parse_message(msg) for msg in messages]

    async def search_emails(self, user_id: str | None = None, query: str = "", limit: int = 10) -> list[EmailSchema]:
        client = await self._get_client(user_id)
        data = client.search_messages(query=query, max_results=limit)
        messages = data.get("value", [])
        return [self._parse_message(msg) for msg in messages]

    async def get_email(
        self, user_id: str | None = None, message_id: str = ""
    ) -> EmailSchema:
        client = await self._get_client(user_id)
        data = client.get_message(message_id)
        return self._parse_message(data)

    async def get_thread(
        self, user_id: str | None = None, thread_id: str = ""
    ) -> ThreadSchema:
        client = await self._get_client(user_id)
        conversation_id = thread_id
        data = None

        try:
            data = client.get_thread(conversation_id)
        except Exception:
            pass

        if not data or not data.get("value"):
            try:
                single_email = await self.get_email(user_id=user_id, message_id=thread_id)
                if single_email.thread_id and single_email.thread_id != conversation_id:
                    conversation_id = single_email.thread_id
                    data = client.get_thread(conversation_id)
                else:
                    return ThreadSchema(
                        id=conversation_id,
                        subject=single_email.subject,
                        messages_count=1,
                        messages=[single_email],
                    )
            except Exception:
                pass

        raw_messages = data.get("value", []) if data else []
        parsed_messages = [self._parse_message(m) for m in raw_messages]
        subject = parsed_messages[0].subject if parsed_messages else ""

        return ThreadSchema(
            id=conversation_id,
            subject=subject,
            messages_count=len(parsed_messages),
            messages=parsed_messages,
        )

    def _parse_message(self, data: dict) -> EmailSchema:
        from_sender = data.get("from", {}).get("emailAddress", {}).get("address", "")
        
        to_recipients = [
            r.get("emailAddress", {}).get("address", "")
            for r in data.get("toRecipients", [])
            if r.get("emailAddress", {}).get("address")
        ]
        
        cc_recipients = [
            r.get("emailAddress", {}).get("address", "")
            for r in data.get("ccRecipients", [])
            if r.get("emailAddress", {}).get("address")
        ]

        subject = data.get("subject", "")
        snippet = data.get("bodyPreview", "")
        
        body_content = data.get("body", {}).get("content", "")
        if body_content and len(body_content) > 5000:
            body_content = body_content[:5000]

        is_read = data.get("isRead", True)

        tz = ZoneInfo(settings.APP_TIMEZONE)
        received_str = data.get("receivedDateTime")
        if received_str:
            try:
                dt = datetime.fromisoformat(received_str.replace("Z", "+00:00")).astimezone(tz)
            except Exception:
                dt = datetime.now(tz)
        else:
            dt = datetime.now(tz)

        attachments = []
        if data.get("hasAttachments"):
            # Include attachment placeholders if present
            attachments = [
                AttachmentSchema(
                    id=data.get("id", ""),
                    filename="attachment",
                    mime_type="application/octet-stream",
                    size=0,
                )
            ]

        return EmailSchema(
            id=data["id"],
            thread_id=data.get("conversationId", ""),
            from_address=from_sender,
            to=to_recipients,
            cc=cc_recipients if cc_recipients else None,
            subject=subject,
            date=dt,
            snippet=snippet,
            body=body_content,
            html_body=None,
            is_read=is_read,
            labels=[],
            folder=data.get("parentFolderId"),
            attachments=attachments,
        )

    async def send_email(
        self,
        user_id: str | None = None,
        to: str = "",
        subject: str = "",
        body: str = "",
        cc: str | None = None,
        bcc: str | None = None,
    ) -> str:
        client = await self._get_client(user_id)
        result = client.send_message(to=to, subject=subject, body=body, cc=cc, bcc=bcc)
        return "sent"

    async def mark_read(self, user_id: str | None = None, message_id: str = "") -> bool:
        client = await self._get_client(user_id)
        client.modify_message(message_id, is_read=True)
        return True

    async def mark_unread(self, user_id: str | None = None, message_id: str = "") -> bool:
        client = await self._get_client(user_id)
        client.modify_message(message_id, is_read=False)
        return True

    async def list_labels(self, user_id: str | None = None) -> list[str]:
        client = await self._get_client(user_id)
        data = client.list_mail_folders()
        folders = data.get("value", [])
        return [f.get("displayName", "") for f in folders if f.get("displayName")]

    async def reply_to_email(
        self,
        user_id: str | None,
        message_id: str,
        body: str,
    ) -> str:
        client = await self._get_client(user_id)
        client.send_reply(message_id=message_id, body=body)
        return "sent"

    async def delete_email(self, user_id: str | None, message_id: str) -> bool:
        client = await self._get_client(user_id)
        client.trash_message(message_id=message_id)
        return True
