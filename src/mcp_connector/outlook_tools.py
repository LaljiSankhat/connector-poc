from __future__ import annotations

from typing import Any

from src.core.db import async_session
from src.providers.outlook.adapter import OutlookProvider


async def list_outlook_emails(
    user_id: str | None = None,
    limit: int = 10,
    label: str | None = None,
    access_token: str | None = None,
) -> list[dict[str, Any]]:
    """
    List recent emails from the user's Outlook inbox.

    Args:
        user_id: The app-level user ID.
        limit: Maximum number of emails to return (default 10).
        label: Optional folder filter.

    Returns:
        List of email objects with id, thread_id, from, to, subject, date, snippet.
    """
    async with async_session() as session:
        provider = OutlookProvider(session, access_token=access_token)
        emails = await provider.list_emails(user_id, limit=limit, label=label)
        return [email.model_dump(mode="json") for email in emails]


async def search_outlook_emails(
    user_id: str | None = None,
    query: str = "",
    limit: int = 10,
    access_token: str | None = None,
) -> list[dict[str, Any]]:
    """
    Search emails in Outlook inbox.

    Args:
        user_id: The app-level user ID.
        query: Outlook search query string.
        limit: Maximum number of emails to return (default 10).
    """
    async with async_session() as session:
        provider = OutlookProvider(session, access_token=access_token)
        emails = await provider.search_emails(user_id, query=query, limit=limit)
        return [email.model_dump(mode="json") for email in emails]


async def get_outlook_email(
    user_id: str | None = None,
    message_id: str = "",
    access_token: str | None = None,
) -> dict[str, Any]:
    """
    Get a single Outlook email by its message ID.

    Args:
        user_id: The app-level user ID.
        message_id: The Outlook message ID.
    """
    async with async_session() as session:
        provider = OutlookProvider(session, access_token=access_token)
        email = await provider.get_email(user_id, message_id)
        return email.model_dump(mode="json")


async def get_outlook_thread(
    thread_id: str,
    user_id: str | None = None,
    access_token: str | None = None,
) -> dict[str, Any]:
    """
    Get a complete Outlook email conversation thread with all messages for full thread summarization.

    Args:
        thread_id: The Outlook conversation ID (or message ID in thread).
        user_id: The app-level user ID.
    """
    async with async_session() as session:
        provider = OutlookProvider(session, access_token=access_token)
        thread = await provider.get_thread(user_id, thread_id)
        return thread.model_dump(mode="json")


async def send_outlook_email(
    user_id: str | None = None,
    to: str = "",
    subject: str = "",
    body: str = "",
    cc: str | None = None,
    bcc: str | None = None,
    access_token: str | None = None,
) -> dict[str, str]:
    """
    Send an email from the user's Outlook account.

    Args:
        user_id: The app-level user ID.
        to: Recipient email address.
        subject: Email subject line.
        body: Email plain text body.
        cc: Optional CC recipient.
        bcc: Optional BCC recipient.
    """
    async with async_session() as session:
        provider = OutlookProvider(session, access_token=access_token)
        message_id = await provider.send_email(
            user_id=user_id, to=to, subject=subject, body=body, cc=cc, bcc=bcc
        )
        return {"message_id": message_id, "status": "sent"}


async def mark_outlook_read(
    user_id: str | None = None,
    message_id: str = "",
    access_token: str | None = None,
) -> dict[str, bool]:
    """
    Mark an Outlook email as read.
    """
    async with async_session() as session:
        provider = OutlookProvider(session, access_token=access_token)
        await provider.mark_read(user_id, message_id)
        return {"success": True}


async def mark_outlook_unread(
    user_id: str | None = None,
    message_id: str = "",
    access_token: str | None = None,
) -> dict[str, bool]:
    """
    Mark an Outlook email as unread.
    """
    async with async_session() as session:
        provider = OutlookProvider(session, access_token=access_token)
        await provider.mark_unread(user_id, message_id)
        return {"success": True}


async def list_outlook_folders(
    user_id: str | None = None,
    access_token: str | None = None,
) -> list[str]:
    """
    List all Outlook mail folders for the user.
    """
    async with async_session() as session:
        provider = OutlookProvider(session, access_token=access_token)
        return await provider.list_labels(user_id)


async def reply_to_outlook_email(
    message_id: str,
    body: str,
    user_id: str | None = None,
    access_token: str | None = None,
) -> dict[str, str]:
    """
    Reply to an existing Outlook email.
    """
    async with async_session() as session:
        provider = OutlookProvider(session, access_token=access_token)
        sent_id = await provider.reply_to_email(user_id, message_id, body)
        return {"message_id": sent_id, "status": "sent"}


async def delete_outlook_email(
    message_id: str,
    user_id: str | None = None,
    access_token: str | None = None,
) -> dict[str, bool]:
    """
    Move an Outlook email to deleted items.
    """
    async with async_session() as session:
        provider = OutlookProvider(session, access_token=access_token)
        await provider.delete_email(user_id, message_id)
        return {"success": True}
