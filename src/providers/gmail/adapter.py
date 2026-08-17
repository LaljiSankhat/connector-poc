from __future__ import annotations

import base64
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.core.db import db_session
from src.core.types import ProviderType
from src.core.utils.schema import CamelCaseModel
from src.providers.base import AttachmentSchema, BaseEmailProvider, EmailSchema, ThreadSchema
from src.mcp_connector.token_broker import TokenBroker
from src.providers.gmail.client import GmailClient


class GmailProvider(BaseEmailProvider):
    def __init__(self, session: AsyncSession, access_token: str | None = None) -> None:
        self.session = session
        self.broker = TokenBroker(session)
        self.access_token = access_token

    async def _get_client(self, user_id: str | None = None):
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
            token = await self.broker.get_valid_access_token(user_id, ProviderType.GMAIL)
        return GmailClient(token)



    async def list_emails(
        self, user_id: str | None = None, limit: int = 10, label: str | None = None
    ) -> list[EmailSchema]:
        client = await self._get_client(user_id)
        data = client.list_messages(max_results=limit, label=label)
        messages = data.get("messages", [])
        results = []
        for msg in messages:
            try:
                results.append(await self.get_email(user_id, msg["id"], format="metadata"))
            except Exception:
                continue
        return results

    async def search_emails(self, user_id: str | None = None, query: str = "", limit: int = 10) -> list[EmailSchema]:
        client = await self._get_client(user_id)
        data = client.search_messages(query=query, max_results=limit)
        messages = data.get("messages", [])
        results = []
        for msg in messages:
            try:
                results.append(await self.get_email(user_id, msg["id"], format="metadata"))
            except Exception:
                continue
        return results

    async def get_email(
        self, user_id: str | None = None, message_id: str = "", format: str = "full"
    ) -> EmailSchema:
        client = await self._get_client(user_id)
        data = client.get_message(message_id, format=format)
        return self._parse_message(data)

    async def get_thread(
        self, user_id: str | None = None, thread_id: str = ""
    ) -> ThreadSchema:
        client = await self._get_client(user_id)
        try:
            data = client.get_thread(thread_id, format="full")
        except Exception:
            # Fallback if a message_id was passed instead of thread_id
            email = await self.get_email(user_id=user_id, message_id=thread_id)
            if email.thread_id and email.thread_id != thread_id:
                data = client.get_thread(email.thread_id, format="full")
                thread_id = email.thread_id
            else:
                return ThreadSchema(
                    id=thread_id,
                    subject=email.subject,
                    messages_count=1,
                    messages=[email],
                )

        raw_messages = data.get("messages", [])
        parsed_messages = [self._parse_message(m) for m in raw_messages]
        subject = parsed_messages[0].subject if parsed_messages else ""

        return ThreadSchema(
            id=data.get("id", thread_id),
            subject=subject,
            messages_count=len(parsed_messages),
            messages=parsed_messages,
        )

    def _parse_message(self, data: dict) -> EmailSchema:
        payload = data.get("payload", {})
        headers = {h["name"].lower(): h["value"] for h in payload.get("headers", [])}

        def get_header(name: str) -> str:
            return headers.get(name.lower(), "")

        label_ids = data.get("labelIds", [])
        is_read = "UNREAD" not in label_ids

        snippet = data.get("snippet", "")

        body = None
        html_body = None
        attachments = []

        if "parts" in payload:
            for part in payload["parts"]:
                if part.get("mimeType") == "text/plain" and "data" in part.get("body", {}):
                    body = base64.urlsafe_b64decode(part["body"]["data"].encode()).decode()
                elif part.get("mimeType") == "text/html" and "data" in part.get("body", {}):
                    # We skip HTML body to save bandwidth/payload limit for ChatGPT
                    html_body = None
                if part.get("filename"):
                    att = part.get("body", {})
                    attachments.append(
                         AttachmentSchema(
                            id=att.get("attachmentId", ""),
                            filename=part["filename"],
                            mime_type=part.get("mimeType", ""),
                            size=att.get("size", 0),
                        )
                    )
        else:
            if payload.get("body", {}).get("data"):
                body = base64.urlsafe_b64decode(payload["body"]["data"].encode()).decode()

        # Truncate body to 5000 characters to ensure it stays within ChatGPT payload limits
        if body:
            body = body[:5000]

        internal_date = int(data.get("internalDate", "0"))
        tz = ZoneInfo(settings.APP_TIMEZONE)
        msg_date = datetime.fromtimestamp(internal_date / 1000, tz=timezone.utc).astimezone(tz)

        to_field = get_header("to")
        cc_field = get_header("cc")

        return EmailSchema(
            id=data["id"],
            thread_id=data.get("threadId", ""),
            from_address=get_header("from"),
            to=[to_field] if to_field else [],
            cc=[cc_field] if cc_field else None,
            subject=get_header("subject"),
            date=msg_date,
            snippet=snippet,
            body=body,
            html_body=html_body,
            is_read=is_read,
            labels=label_ids,
            folder=None,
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
        profile = client.get_profile()
        sender = profile["emailAddress"]
        result = client.send_message(sender=sender, to=to, subject=subject, body=body, cc=cc, bcc=bcc)
        return result["id"]

    async def mark_read(self, user_id: str | None = None, message_id: str = "") -> bool:
        client = await self._get_client(user_id)
        client.modify_message(message_id, remove_labels=["UNREAD"])
        return True

    async def mark_unread(self, user_id: str | None = None, message_id: str = "") -> bool:
        client = await self._get_client(user_id)
        client.modify_message(message_id, add_labels=["UNREAD"])
        return True

    async def list_labels(self, user_id: str | None = None) -> list[str]:
        client = await self._get_client(user_id)
        data = client.list_labels()
        labels = data.get("labels", [])
        return [l["name"] for l in labels if l["type"] == "user"]

    async def reply_to_email(
        self,
        user_id: str | None,
        message_id: str,
        body: str,
    ) -> str:
        client = await self._get_client(user_id)
        result = client.send_reply(message_id=message_id, body=body)
        return result["id"]

    async def delete_email(self, user_id: str | None, message_id: str) -> bool:
        client = await self._get_client(user_id)
        client.trash_message(message_id=message_id)
        return True
