from __future__ import annotations

import logging
from typing import Any

from mcp.server.fastmcp import FastMCP

from src.mcp import tools

logger = logging.getLogger("uvicorn")

mcp = FastMCP(
    "gmail-mcp-connector",
    dependencies=["httpx", "sqlalchemy"],
    mount_path="/mcp",
)


@mcp.tool()
async def list_emails(
    user_id: str,
    limit: int = 10,
    label: str | None = None,
) -> list[dict[str, Any]]:
    """
    List recent emails from the user's Gmail inbox.

    Args:
        user_id: The app-level user ID.
        limit: Maximum number of emails to return (default 10).
        label: Optional Gmail label filter (e.g. INBOX, SENT, UNREAD).
    """
    return await tools.list_emails(user_id=user_id, limit=limit, label=label)


@mcp.tool()
async def search_emails(
    user_id: str,
    query: str,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """
    Search emails using Gmail search syntax.

    Args:
        user_id: The app-level user ID.
        query: Gmail search query string (e.g. "from:alice subject:meeting").
        limit: Maximum number of emails to return (default 10).
    """
    return await tools.search_emails(user_id=user_id, query=query, limit=limit)


@mcp.tool()
async def get_email(user_id: str, message_id: str) -> dict[str, Any]:
    """
    Get a single email by its message ID.

    Args:
        user_id: The app-level user ID.
        message_id: The Gmail message ID.
    """
    return await tools.get_email(user_id=user_id, message_id=message_id)


@mcp.tool()
async def send_email(
    user_id: str,
    to: str,
    subject: str,
    body: str,
    cc: str | None = None,
    bcc: str | None = None,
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
    """
    return await tools.send_email(
        user_id=user_id, to=to, subject=subject, body=body, cc=cc, bcc=bcc
    )


@mcp.tool()
async def mark_read(user_id: str, message_id: str) -> dict[str, bool]:
    """
    Mark an email as read.

    Args:
        user_id: The app-level user ID.
        message_id: The Gmail message ID.
    """
    return await tools.mark_read(user_id=user_id, message_id=message_id)


@mcp.tool()
async def mark_unread(user_id: str, message_id: str) -> dict[str, bool]:
    """
    Mark an email as unread.

    Args:
        user_id: The app-level user ID.
        message_id: The Gmail message ID.
    """
    return await tools.mark_unread(user_id=user_id, message_id=message_id)


@mcp.tool()
async def list_labels(user_id: str) -> list[str]:
    """
    List all Gmail labels for the user.

    Args:
        user_id: The app-level user ID.
    """
    return await tools.list_labels(user_id=user_id)

