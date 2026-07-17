from __future__ import annotations

from typing import Any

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
    from src.core.db import async_session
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
    from src.core.db import async_session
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
    from src.core.db import async_session
    async with async_session() as session:
        provider = GmailProvider(session, access_token=access_token)
        email = await provider.get_email(user_id, message_id)
        return email.model_dump(mode="json")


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
    from src.core.db import async_session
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
    from src.core.db import async_session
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
    from src.core.db import async_session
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
    from src.core.db import async_session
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
    from src.core.db import async_session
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
    from src.core.db import async_session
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
    from src.core.db import async_session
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
    from src.core.db import async_session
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
    from src.core.db import async_session
    async with async_session() as session:
        provider = GmailProvider(session, access_token=access_token)
        emails = await provider.list_emails(user_id, limit=limit, label="STARRED")
        return [email.model_dump(mode="json") for email in emails]
