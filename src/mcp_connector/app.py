from __future__ import annotations

import logging
from typing import Any

from mcp.server.fastmcp import FastMCP, Context
from mcp.server.streamable_http import TransportSecuritySettings

from src.config import settings
from src.mcp_connector import tools
from src.mcp_connector import outlook_tools

logger = logging.getLogger("uvicorn")


# Parse public URL host to whitelist it
allowed_hosts = ["localhost", "127.0.0.1", "0.0.0.0"]
if settings.PUBLIC_URL:
    pub_host = settings.PUBLIC_URL.replace("https://", "").replace("http://", "").split("/")[0].split(":")[0]
    allowed_hosts.append(pub_host)

# Configure transport security, disabling DNS rebinding check for smooth ngrok tunneling
transport_security = TransportSecuritySettings(
    enable_dns_rebinding_protection=False,
    allowed_hosts=allowed_hosts,
    allowed_origins=["*"]
)

mcp = FastMCP(
    "gmail-mcp-connector",
    dependencies=["httpx", "sqlalchemy"],
    mount_path="/mcp",
    transport_security=transport_security,
)


def get_auth_token(ctx: Context) -> str | None:
    try:
        request = ctx.request_context.request
        if request:
            auth_header = request.headers.get("authorization")
            if auth_header and auth_header.startswith("Bearer "):
                return auth_header.replace("Bearer ", "", 1)
    except Exception:
        pass
    return None


@mcp.tool()
async def list_emails(
    ctx: Context,
    user_id: str | None = None,
    limit: int = 10,
    label: str | None = None,
) -> list[dict[str, Any]]:
    """
    List recent emails from the user's Gmail inbox.

    Args:
        user_id: The app-level user ID (optional if authenticated via OAuth).
        limit: Maximum number of emails to return (default 10).
        label: Optional Gmail label filter (e.g. INBOX, SENT, UNREAD).
    """
    token = get_auth_token(ctx)
    return await tools.list_emails(user_id=user_id, limit=limit, label=label, access_token=token)


@mcp.tool()
async def search_emails(
    ctx: Context,
    query: str,
    user_id: str | None = None,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """
    Search emails using Gmail search syntax.

    Args:
        query: Gmail search query string (e.g. "from:alice subject:meeting").
        user_id: The app-level user ID (optional if authenticated via OAuth).
        limit: Maximum number of emails to return (default 10).
    """
    token = get_auth_token(ctx)
    return await tools.search_emails(user_id=user_id, query=query, limit=limit, access_token=token)


@mcp.tool()
async def get_email(
    ctx: Context,
    message_id: str,
    user_id: str | None = None,
) -> dict[str, Any]:
    """
    Get a single email by its message ID.

    Args:
        message_id: The Gmail message ID.
        user_id: The app-level user ID (optional if authenticated via OAuth).
    """
    token = get_auth_token(ctx)
    return await tools.get_email(user_id=user_id, message_id=message_id, access_token=token)


@mcp.tool()
async def get_gmail_thread(
    ctx: Context,
    thread_id: str,
    user_id: str | None = None,
) -> dict[str, Any]:
    """
    Get a complete Gmail email thread with all messages in chronological order for full conversation summarization.

    Args:
        thread_id: The Gmail thread ID (or message ID in thread).
        user_id: The app-level user ID (optional if authenticated via OAuth).
    """
    token = get_auth_token(ctx)
    return await tools.get_gmail_thread(thread_id=thread_id, user_id=user_id, access_token=token)


@mcp.tool()
async def send_email(
    ctx: Context,
    to: str,
    subject: str,
    body: str,
    user_id: str | None = None,
    cc: str | None = None,
    bcc: str | None = None,
) -> dict[str, str]:
    """
    Send an email from the user's Gmail account.

    Args:
        to: Recipient email address.
        subject: Email subject line.
        body: Email plain text body.
        user_id: The app-level user ID (optional if authenticated via OAuth).
        cc: Optional CC recipient.
        bcc: Optional BCC recipient.
    """
    token = get_auth_token(ctx)
    return await tools.send_email(
        user_id=user_id, to=to, subject=subject, body=body, cc=cc, bcc=bcc, access_token=token
    )


@mcp.tool()
async def mark_read(
    ctx: Context,
    message_id: str,
    user_id: str | None = None,
) -> dict[str, bool]:
    """
    Mark an email as read.

    Args:
        message_id: The Gmail message ID.
        user_id: The app-level user ID (optional if authenticated via OAuth).
    """
    token = get_auth_token(ctx)
    return await tools.mark_read(user_id=user_id, message_id=message_id, access_token=token)


@mcp.tool()
async def mark_unread(
    ctx: Context,
    message_id: str,
    user_id: str | None = None,
) -> dict[str, bool]:
    """
    Mark an email as unread.

    Args:
        message_id: The Gmail message ID.
        user_id: The app-level user ID (optional if authenticated via OAuth).
    """
    token = get_auth_token(ctx)
    return await tools.mark_unread(user_id=user_id, message_id=message_id, access_token=token)


@mcp.tool()
async def list_labels(
    ctx: Context,
    user_id: str | None = None,
) -> list[str]:
    """
    List all Gmail labels for the user.

    Args:
        user_id: The app-level user ID (optional if authenticated via OAuth).
    """
    token = get_auth_token(ctx)
    return await tools.list_labels(user_id=user_id, access_token=token)


@mcp.tool()
async def reply_to_email(
    ctx: Context,
    message_id: str,
    body: str,
    user_id: str | None = None,
) -> dict[str, str]:
    """
    Reply to an existing email thread.

    Args:
        message_id: The Gmail message ID to reply to.
        body: The plain text body of the reply.
        user_id: The app-level user ID (optional if authenticated via OAuth).
    """
    token = get_auth_token(ctx)
    return await tools.reply_to_email(
        user_id=user_id, message_id=message_id, body=body, access_token=token
    )


@mcp.tool()
async def delete_email(
    ctx: Context,
    message_id: str,
    user_id: str | None = None,
) -> dict[str, bool]:
    """
    Move an email to trash.

    Args:
        message_id: The Gmail message ID to delete.
        user_id: The app-level user ID (optional if authenticated via OAuth).
    """
    token = get_auth_token(ctx)
    return await tools.delete_email(
        user_id=user_id, message_id=message_id, access_token=token
    )


@mcp.tool()
async def get_important_emails(
    ctx: Context,
    user_id: str | None = None,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """
    List important emails (labeled as IMPORTANT) from the user's Gmail inbox.

    Args:
        user_id: The app-level user ID (optional if authenticated via OAuth).
        limit: Maximum number of emails to return (default 10).
    """
    token = get_auth_token(ctx)
    return await tools.get_important_emails(
        user_id=user_id, limit=limit, access_token=token
    )


@mcp.tool()
async def get_unread_emails(
    ctx: Context,
    user_id: str | None = None,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """
    List unread emails (labeled as UNREAD) from the user's Gmail inbox.

    Args:
        user_id: The app-level user ID (optional if authenticated via OAuth).
        limit: Maximum number of emails to return (default 10).
    """
    token = get_auth_token(ctx)
    return await tools.get_unread_emails(
        user_id=user_id, limit=limit, access_token=token
    )


@mcp.tool()
async def get_starred_emails(
    ctx: Context,
    user_id: str | None = None,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """
    List starred/flagged emails (labeled as STARRED) from the user's Gmail inbox.

    Args:
        user_id: The app-level user ID (optional if authenticated via OAuth).
        limit: Maximum number of emails to return (default 10).
    """
    token = get_auth_token(ctx)
    return await tools.get_starred_emails(
        user_id=user_id, limit=limit, access_token=token
    )


# ---------------------------------------------------------------------------
# Outlook MCP Tools
# ---------------------------------------------------------------------------

@mcp.tool()
async def list_outlook_emails(
    ctx: Context,
    user_id: str | None = None,
    limit: int = 10,
    label: str | None = None,
) -> list[dict[str, Any]]:
    """List recent emails from the user's Outlook inbox."""
    token = get_auth_token(ctx)
    return await outlook_tools.list_outlook_emails(user_id=user_id, limit=limit, label=label, access_token=token)


@mcp.tool()
async def search_outlook_emails(
    ctx: Context,
    query: str,
    user_id: str | None = None,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Search emails in the user's Outlook inbox."""
    token = get_auth_token(ctx)
    return await outlook_tools.search_outlook_emails(user_id=user_id, query=query, limit=limit, access_token=token)


@mcp.tool()
async def get_outlook_email(
    ctx: Context,
    message_id: str,
    user_id: str | None = None,
) -> dict[str, Any]:
    """Get a single Outlook email by message ID."""
    token = get_auth_token(ctx)
    return await outlook_tools.get_outlook_email(user_id=user_id, message_id=message_id, access_token=token)


@mcp.tool()
async def get_outlook_thread(
    ctx: Context,
    thread_id: str,
    user_id: str | None = None,
) -> dict[str, Any]:
    """Get a complete Outlook email conversation thread with all messages for full conversation summarization."""
    token = get_auth_token(ctx)
    return await outlook_tools.get_outlook_thread(thread_id=thread_id, user_id=user_id, access_token=token)


@mcp.tool()
async def send_outlook_email(
    ctx: Context,
    to: str,
    subject: str,
    body: str,
    user_id: str | None = None,
    cc: str | None = None,
    bcc: str | None = None,
) -> dict[str, str]:
    """Send an email from the user's Outlook account."""
    token = get_auth_token(ctx)
    return await outlook_tools.send_outlook_email(
        user_id=user_id, to=to, subject=subject, body=body, cc=cc, bcc=bcc, access_token=token
    )


@mcp.tool()
async def mark_outlook_read(
    ctx: Context,
    message_id: str,
    user_id: str | None = None,
) -> dict[str, bool]:
    """Mark an Outlook email as read."""
    token = get_auth_token(ctx)
    return await outlook_tools.mark_outlook_read(user_id=user_id, message_id=message_id, access_token=token)


@mcp.tool()
async def mark_outlook_unread(
    ctx: Context,
    message_id: str,
    user_id: str | None = None,
) -> dict[str, bool]:
    """Mark an Outlook email as unread."""
    token = get_auth_token(ctx)
    return await outlook_tools.mark_outlook_unread(user_id=user_id, message_id=message_id, access_token=token)


@mcp.tool()
async def list_outlook_folders(
    ctx: Context,
    user_id: str | None = None,
) -> list[str]:
    """List all Outlook mail folders."""
    token = get_auth_token(ctx)
    return await outlook_tools.list_outlook_folders(user_id=user_id, access_token=token)


@mcp.tool()
async def reply_to_outlook_email(
    ctx: Context,
    message_id: str,
    body: str,
    user_id: str | None = None,
) -> dict[str, str]:
    """Reply to an existing Outlook email thread."""
    token = get_auth_token(ctx)
    return await outlook_tools.reply_to_outlook_email(
        user_id=user_id, message_id=message_id, body=body, access_token=token
    )


@mcp.tool()
async def delete_outlook_email(
    ctx: Context,
    message_id: str,
    user_id: str | None = None,
) -> dict[str, bool]:
    """Move an Outlook email to deleted items."""
    token = get_auth_token(ctx)
    return await outlook_tools.delete_outlook_email(
        user_id=user_id, message_id=message_id, access_token=token
    )


# ---------------------------------------------------------------------------
# Account Management & User Tools
# ---------------------------------------------------------------------------

@mcp.tool()
async def get_user_info(
    ctx: Context,
    user_id: str | None = None,
) -> dict[str, Any]:
    """
    Get current user information and list connected Google or Outlook email accounts.

    Args:
        user_id: The app-level user ID (optional if authenticated via OAuth token).
    """
    token = get_auth_token(ctx)
    return await tools.get_user_info(user_id=user_id, access_token=token)


@mcp.tool()
async def logout_user(
    ctx: Context,
    user_id: str | None = None,
) -> dict[str, Any]:
    """
    Log out the user by revoking and deleting all stored Google and Outlook OAuth connections from the database.

    Args:
        user_id: The app-level user ID (optional if authenticated via OAuth token).
    """
    token = get_auth_token(ctx)
    return await tools.logout_user(user_id=user_id, access_token=token)


@mcp.tool()
async def get_current_datetime(
    ctx: Context,
) -> dict[str, str]:
    """
    Get current Indian Standard Time (IST, UTC+5:30) date, time, and day of week.
    Use this to determine current date/time boundaries when searching or filtering emails.
    """
    return tools.get_current_datetime()



