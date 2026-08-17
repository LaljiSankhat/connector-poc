from __future__ import annotations

from typing import Any, List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, Query, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from src.core.db import async_session
from src.providers.gmail.adapter import GmailProvider
from src.core.utils.schema import BaseResponse

gmail_router = APIRouter(prefix="/gmail", tags=["Gmail"])
security = HTTPBearer(auto_error=False)


class SendEmailRequest(BaseModel):
    user_id: Optional[str] = Field(None, description="The app-level user ID (if not using direct OAuth Bearer token)")
    to: str = Field(..., description="Recipient email address")
    subject: str = Field(..., description="Email subject line")
    body: str = Field(..., description="Email plain text body")
    cc: Optional[str] = Field(None, description="Optional CC recipient")
    bcc: Optional[str] = Field(None, description="Optional BCC recipient")


class MarkReadRequest(BaseModel):
    user_id: Optional[str] = Field(None, description="The app-level user ID (if not using direct OAuth Bearer token)")


def get_access_token(credentials: Optional[HTTPAuthorizationCredentials]) -> Optional[str]:
    return credentials.credentials if credentials else None


@gmail_router.get(
    "/emails",
    status_code=status.HTTP_200_OK,
    name="List recent emails",
    description="List recent emails from the user's Gmail inbox",
    operation_id="list_emails",
)
async def list_emails(
    user_id: Optional[str] = Query(None, description="The app-level user ID"),
    limit: int = Query(10, description="Maximum number of emails to return"),
    label: Optional[str] = Query(None, description="Optional Gmail label filter (e.g. INBOX, SENT, UNREAD)"),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> BaseResponse[List[dict]]:
    token = get_access_token(credentials)
    async with async_session() as session:
        provider = GmailProvider(session, access_token=token)
        emails = await provider.list_emails(user_id=user_id, limit=limit, label=label)
        return BaseResponse(data=[email.model_dump(mode="json") for email in emails])


@gmail_router.get(
    "/emails/search",
    status_code=status.HTTP_200_OK,
    name="Search emails",
    description="Search emails using Gmail search syntax",
    operation_id="search_emails",
)
async def search_emails(
    query: str = Query(..., description="Gmail search query string (e.g. 'from:alice subject:meeting')"),
    user_id: Optional[str] = Query(None, description="The app-level user ID"),
    limit: int = Query(10, description="Maximum number of emails to return"),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> BaseResponse[List[dict]]:
    token = get_access_token(credentials)
    async with async_session() as session:
        provider = GmailProvider(session, access_token=token)
        emails = await provider.search_emails(user_id=user_id, query=query, limit=limit)
        return BaseResponse(data=[email.model_dump(mode="json") for email in emails])


@gmail_router.get(
    "/emails/{message_id}",
    status_code=status.HTTP_200_OK,
    name="Get email detail",
    description="Get a single email by its message ID",
    operation_id="get_email",
)
async def get_email(
    message_id: str,
    user_id: Optional[str] = Query(None, description="The app-level user ID"),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> BaseResponse[dict]:
    token = get_access_token(credentials)
    async with async_session() as session:
        provider = GmailProvider(session, access_token=token)
        email = await provider.get_email(user_id=user_id, message_id=message_id)
        return BaseResponse(data=email.model_dump(mode="json"))


@gmail_router.get(
    "/threads/{thread_id}",
    status_code=status.HTTP_200_OK,
    name="Get complete email thread",
    description="Get a complete email thread with all messages in the conversation for full thread summarization",
    operation_id="get_gmail_thread",
)
async def get_gmail_thread(
    thread_id: str,
    user_id: Optional[str] = Query(None, description="The app-level user ID"),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> BaseResponse[dict]:
    token = get_access_token(credentials)
    async with async_session() as session:
        provider = GmailProvider(session, access_token=token)
        thread = await provider.get_thread(user_id=user_id, thread_id=thread_id)
        return BaseResponse(data=thread.model_dump(mode="json"))


@gmail_router.post(
    "/emails/send",
    status_code=status.HTTP_200_OK,
    name="Send email",
    description="Send an email from the user's Gmail account",
    operation_id="send_email",
)
async def send_email(
    request: SendEmailRequest,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> BaseResponse[dict]:
    token = get_access_token(credentials)
    async with async_session() as session:
        provider = GmailProvider(session, access_token=token)
        message_id = await provider.send_email(
            user_id=request.user_id,
            to=request.to,
            subject=request.subject,
            body=request.body,
            cc=request.cc,
            bcc=request.bcc,
        )
        return BaseResponse(data={"message_id": message_id, "status": "sent"})


@gmail_router.post(
    "/emails/{message_id}/read",
    status_code=status.HTTP_200_OK,
    name="Mark email as read",
    description="Mark an email as read",
    operation_id="mark_read",
)
async def mark_read(
    message_id: str,
    request: MarkReadRequest,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> BaseResponse[dict]:
    token = get_access_token(credentials)
    async with async_session() as session:
        provider = GmailProvider(session, access_token=token)
        await provider.mark_read(user_id=request.user_id, message_id=message_id)
        return BaseResponse(data={"success": True})


@gmail_router.post(
    "/emails/{message_id}/unread",
    status_code=status.HTTP_200_OK,
    name="Mark email as unread",
    description="Mark an email as unread",
    operation_id="mark_unread",
)
async def mark_unread(
    message_id: str,
    request: MarkReadRequest,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> BaseResponse[dict]:
    token = get_access_token(credentials)
    async with async_session() as session:
        provider = GmailProvider(session, access_token=token)
        await provider.mark_unread(user_id=request.user_id, message_id=message_id)
        return BaseResponse(data={"success": True})


@gmail_router.get(
    "/labels",
    status_code=status.HTTP_200_OK,
    name="List labels",
    description="List all Gmail labels for the user",
    operation_id="list_labels",
)
async def list_labels(
    user_id: Optional[str] = Query(None, description="The app-level user ID"),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> BaseResponse[List[str]]:
    token = get_access_token(credentials)
    async with async_session() as session:
        provider = GmailProvider(session, access_token=token)
        data = await provider.list_labels(user_id=user_id)
        return BaseResponse(data=data)


class ReplyEmailRequest(BaseModel):
    user_id: Optional[str] = Field(None, description="The app-level user ID (if not using direct OAuth Bearer token)")
    body: str = Field(..., description="The plain text reply body")


@gmail_router.post(
    "/emails/{message_id}/reply",
    status_code=status.HTTP_200_OK,
    name="Reply to email",
    description="Reply to an email thread",
    operation_id="reply_to_email",
)
async def reply_to_email(
    message_id: str,
    request: ReplyEmailRequest,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> BaseResponse[dict]:
    token = get_access_token(credentials)
    async with async_session() as session:
        provider = GmailProvider(session, access_token=token)
        sent_id = await provider.reply_to_email(
            user_id=request.user_id,
            message_id=message_id,
            body=request.body,
        )
        return BaseResponse(data={"message_id": sent_id, "status": "sent"})


@gmail_router.delete(
    "/emails/{message_id}",
    status_code=status.HTTP_200_OK,
    name="Delete email",
    description="Move an email to trash",
    operation_id="delete_email",
)
async def delete_email(
    message_id: str,
    user_id: Optional[str] = Query(None, description="The app-level user ID"),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> BaseResponse[dict]:
    token = get_access_token(credentials)
    async with async_session() as session:
        provider = GmailProvider(session, access_token=token)
        await provider.delete_email(user_id=user_id, message_id=message_id)
        return BaseResponse(data={"success": True})


@gmail_router.get(
    "/emails/filter/important",
    status_code=status.HTTP_200_OK,
    name="List important emails",
    description="List recent important emails from the user's Gmail inbox",
    operation_id="get_important_emails",
)
async def get_important_emails(
    user_id: Optional[str] = Query(None, description="The app-level user ID"),
    limit: int = Query(10, description="Maximum number of emails to return"),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> BaseResponse[List[dict]]:
    token = get_access_token(credentials)
    async with async_session() as session:
        provider = GmailProvider(session, access_token=token)
        emails = await provider.list_emails(user_id=user_id, limit=limit, label="IMPORTANT")
        return BaseResponse(data=[email.model_dump(mode="json") for email in emails])


@gmail_router.get(
    "/emails/filter/unread",
    status_code=status.HTTP_200_OK,
    name="List unread emails",
    description="List recent unread emails from the user's Gmail inbox",
    operation_id="get_unread_emails",
)
async def get_unread_emails(
    user_id: Optional[str] = Query(None, description="The app-level user ID"),
    limit: int = Query(10, description="Maximum number of emails to return"),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> BaseResponse[List[dict]]:
    token = get_access_token(credentials)
    async with async_session() as session:
        provider = GmailProvider(session, access_token=token)
        emails = await provider.list_emails(user_id=user_id, limit=limit, label="UNREAD")
        return BaseResponse(data=[email.model_dump(mode="json") for email in emails])


@gmail_router.get(
    "/emails/filter/starred",
    status_code=status.HTTP_200_OK,
    name="List starred emails",
    description="List recent starred emails from the user's Gmail inbox",
    operation_id="get_starred_emails",
)
async def get_starred_emails(
    user_id: Optional[str] = Query(None, description="The app-level user ID"),
    limit: int = Query(10, description="Maximum number of emails to return"),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> BaseResponse[List[dict]]:
    token = get_access_token(credentials)
    async with async_session() as session:
        provider = GmailProvider(session, access_token=token)
        emails = await provider.list_emails(user_id=user_id, limit=limit, label="STARRED")
        return BaseResponse(data=[email.model_dump(mode="json") for email in emails])
