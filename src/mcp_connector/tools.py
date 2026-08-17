from __future__ import annotations

from typing import Any

from src.core.db import async_session
from src.mcp_connector.token_broker import TokenBroker
from src.providers.gmail.adapter import GmailProvider


async def list_emails(
    user_id: str | None = None,
    limit: int = 10,
    label: str | None = None,
    access_token: str | None = None,
) -> list[dict[str, Any]]:
    """
    List recent emails from the user's Gmail inbox.

    Args:
        user_id: The app-level user ID.
        limit: Maximum number of emails to return (default 10).
        label: Optional Gmail label filter (e.g. INBOX, SENT, UNREAD).

    Returns:
        List of email objects with id, thread_id, from, to, subject, date, snippet, labels.
    """
    async with async_session() as session:
        provider = GmailProvider(session, access_token=access_token)
        emails = await provider.list_emails(user_id, limit=limit, label=label)
        return [email.model_dump(mode="json") for email in emails]


async def search_emails(
    user_id: str | None = None,
    query: str = "",
    limit: int = 10,
    access_token: str | None = None,
) -> list[dict[str, Any]]:
    """
    Search emails using Gmail search syntax.

    Args:
        user_id: The app-level user ID.
        query: Gmail search query string (e.g. "from:alice subject:meeting").
        limit: Maximum number of emails to return (default 10).

    Returns:
        List of matching email objects.
    """
    async with async_session() as session:
        provider = GmailProvider(session, access_token=access_token)
        emails = await provider.search_emails(user_id, query=query, limit=limit)
        return [email.model_dump(mode="json") for email in emails]


async def get_email(
    user_id: str | None = None,
    message_id: str = "",
    access_token: str | None = None,
) -> dict[str, Any]:
    """
    Get a single email by its message ID.

    Args:
        user_id: The app-level user ID.
        message_id: The Gmail message ID.

    Returns:
        Full email object including body and attachments.
    """
    async with async_session() as session:
        provider = GmailProvider(session, access_token=access_token)
        email = await provider.get_email(user_id, message_id)
        return email.model_dump(mode="json")


async def get_gmail_thread(
    thread_id: str,
    user_id: str | None = None,
    access_token: str | None = None,
) -> dict[str, Any]:
    """
    Get a complete email thread with all messages in chronological order for full summarization.

    Args:
        thread_id: The Gmail thread ID (or message ID in thread).
        user_id: The app-level user ID.

    Returns:
        Thread object containing subject, messages_count, and all messages in the thread.
    """
    async with async_session() as session:
        provider = GmailProvider(session, access_token=access_token)
        thread = await provider.get_thread(user_id, thread_id)
        return thread.model_dump(mode="json")


async def send_email(
    user_id: str | None = None,
    to: str = "",
    subject: str = "",
    body: str = "",
    cc: str | None = None,
    bcc: str | None = None,
    access_token: str | None = None,
) -> dict[str, str]:
    """
    Send an email from the user's Gmail account.

    Args:
        user_id: The app-level user ID.
        to: Recipient email address.
        subject: Email subject line.
        body: Email plain text body.
        cc: Optional CC recipient.
        bcc: Optional BCC recipient.

    Returns:
        Dict with the sent message ID.
    """
    async with async_session() as session:
        provider = GmailProvider(session, access_token=access_token)
        message_id = await provider.send_email(
            user_id=user_id,
            to=to,
            subject=subject,
            body=body,
            cc=cc,
            bcc=bcc,
        )
        return {"message_id": message_id, "status": "sent"}


async def mark_read(
    user_id: str | None = None,
    message_id: str = "",
    access_token: str | None = None,
) -> dict[str, bool]:
    """
    Mark an email as read.

    Args:
        user_id: The app-level user ID.
        message_id: The Gmail message ID.

    Returns:
        Dict with success status.
    """
    async with async_session() as session:
        provider = GmailProvider(session, access_token=access_token)
        await provider.mark_read(user_id, message_id)
        return {"success": True}


async def mark_unread(
    user_id: str | None = None,
    message_id: str = "",
    access_token: str | None = None,
) -> dict[str, bool]:
    """
    Mark an email as unread.

    Args:
        user_id: The app-level user ID.
        message_id: The Gmail message ID.

    Returns:
        Dict with success status.
    """
    async with async_session() as session:
        provider = GmailProvider(session, access_token=access_token)
        await provider.mark_unread(user_id, message_id)
        return {"success": True}


async def list_labels(
    user_id: str | None = None,
    access_token: str | None = None,
) -> list[str]:
    """
    List all Gmail labels for the user.

    Args:
        user_id: The app-level user ID.

    Returns:
        List of label names.
    """
    async with async_session() as session:
        provider = GmailProvider(session, access_token=access_token)
        return await provider.list_labels(user_id)


async def reply_to_email(
    message_id: str,
    body: str,
    user_id: str | None = None,
    access_token: str | None = None,
) -> dict[str, str]:
    """
    Reply to an existing email thread.

    Args:
        message_id: The Gmail message ID to reply to.
        body: The plain text body of the reply.
        user_id: The app-level user ID.
    """
    async with async_session() as session:
        provider = GmailProvider(session, access_token=access_token)
        sent_id = await provider.reply_to_email(user_id, message_id, body)
        return {"message_id": sent_id, "status": "sent"}


async def delete_email(
    message_id: str,
    user_id: str | None = None,
    access_token: str | None = None,
) -> dict[str, bool]:
    """
    Move an email to trash.

    Args:
        message_id: The Gmail message ID to delete.
        user_id: The app-level user ID.
    """
    async with async_session() as session:
        provider = GmailProvider(session, access_token=access_token)
        await provider.delete_email(user_id, message_id)
        return {"success": True}


async def get_important_emails(
    user_id: str | None = None,
    limit: int = 10,
    access_token: str | None = None,
) -> list[dict[str, Any]]:
    """
    List important emails (labeled as IMPORTANT) from the user's Gmail inbox.
    """
    async with async_session() as session:
        provider = GmailProvider(session, access_token=access_token)
        emails = await provider.list_emails(user_id, limit=limit, label="IMPORTANT")
        return [email.model_dump(mode="json") for email in emails]


async def get_unread_emails(
    user_id: str | None = None,
    limit: int = 10,
    access_token: str | None = None,
) -> list[dict[str, Any]]:
    """
    List unread emails (labeled as UNREAD) from the user's Gmail inbox.
    """
    async with async_session() as session:
        provider = GmailProvider(session, access_token=access_token)
        emails = await provider.list_emails(user_id, limit=limit, label="UNREAD")
        return [email.model_dump(mode="json") for email in emails]


async def get_starred_emails(
    user_id: str | None = None,
    limit: int = 10,
    access_token: str | None = None,
) -> list[dict[str, Any]]:
    """
    List starred/flagged emails (labeled as STARRED) from the user's Gmail inbox.
    """
    async with async_session() as session:
        provider = GmailProvider(session, access_token=access_token)
        emails = await provider.list_emails(user_id, limit=limit, label="STARRED")
        return [email.model_dump(mode="json") for email in emails]


def resolve_user_id(access_token: str | None, user_id: str | None = None) -> str | None:
    if access_token and access_token.startswith("eyJ"):
        from jose import jwt
        from src.config import settings
        try:
            payload = jwt.decode(access_token, settings.CUSTOM_OAUTH_JWT_SECRET, algorithms=["HS256"])
            email = payload.get("email")
            if email:
                return email
        except Exception:
            pass
    return user_id


async def get_user_info(
    user_id: str | None = None,
    access_token: str | None = None,
) -> dict[str, Any]:
    from src.apps.oauth.services.oauth_service import OAuthService
    resolved_id = resolve_user_id(access_token, user_id)
    if not resolved_id:
        return {"error": "Unauthorized: No valid user token or user_id provided"}
    
    async with async_session() as session:
        service = OAuthService()
        connections = await service.list_connections(session, resolved_id)
        connected_accounts = [
            {
                "provider": c.provider,
                "email": c.provider_account_email,
                "connected_at": c.created_at.isoformat() if c.created_at else None,
                "last_used_at": c.last_used_at.isoformat() if c.last_used_at else None,
            }
            for c in connections
        ]
        return {
            "app_user_email": resolved_id,
            "connected_accounts": connected_accounts,
        }


async def logout_user(
    user_id: str | None = None,
    access_token: str | None = None,
) -> dict[str, Any]:
    from src.apps.oauth.services.oauth_service import OAuthService
    resolved_id = resolve_user_id(access_token, user_id)
    if not resolved_id:
        return {"error": "Unauthorized: No valid user token or user_id provided"}

    async with async_session() as session:
        service = OAuthService()
        count = await service.revoke_all_connections(session, resolved_id)
        return {
            "success": True,
            "message": f"Successfully logged out. Revoked {count} connection(s).",
            "revoked_count": count,
        }


def get_current_datetime() -> dict[str, str]:
    from datetime import datetime
    from zoneinfo import ZoneInfo
    from src.config import settings

    tz_name = settings.APP_TIMEZONE
    tz = ZoneInfo(tz_name)
    now = datetime.now(tz)
    return {
        "current_datetime": now.strftime("%Y-%m-%d %H:%M:%S %Z"),
        "timezone": tz_name,
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M:%S"),
        "day_of_week": now.strftime("%A"),
    }

