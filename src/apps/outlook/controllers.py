from __future__ import annotations

from typing import List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, Query, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from src.core.db import async_session
from src.providers.outlook.adapter import OutlookProvider
from src.core.utils.schema import BaseResponse

outlook_router = APIRouter(prefix="/outlook", tags=["Outlook"])
security = HTTPBearer(auto_error=False)


class SendOutlookEmailRequest(BaseModel):
    user_id: Optional[str] = Field(None, description="The app-level user ID (if not using direct OAuth Bearer token)")
    to: str = Field(..., description="Recipient email address")
    subject: str = Field(..., description="Email subject line")
    body: str = Field(..., description="Email plain text body")
    cc: Optional[str] = Field(None, description="Optional CC recipient")
    bcc: Optional[str] = Field(None, description="Optional BCC recipient")


class ReplyOutlookEmailRequest(BaseModel):
    user_id: Optional[str] = Field(None, description="The app-level user ID (if not using direct OAuth Bearer token)")
    body: str = Field(..., description="The plain text body of the reply")


class MarkReadRequest(BaseModel):
    user_id: Optional[str] = Field(None, description="The app-level user ID (if not using direct OAuth Bearer token)")


def get_access_token(credentials: Optional[HTTPAuthorizationCredentials]) -> Optional[str]:
    return credentials.credentials if credentials else None


@outlook_router.get(
    "/emails",
    status_code=status.HTTP_200_OK,
    name="List recent Outlook emails",
    description="List recent emails from the user's Outlook inbox",
    operation_id="list_outlook_emails",
)
async def list_emails(
    user_id: Optional[str] = Query(None, description="The app-level user ID"),
    limit: int = Query(10, description="Maximum number of emails to return"),
    label: Optional[str] = Query(None, description="Optional folder filter"),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> BaseResponse[List[dict]]:
    token = get_access_token(credentials)
    async with async_session() as session:
        provider = OutlookProvider(session, access_token=token)
        emails = await provider.list_emails(user_id=user_id, limit=limit, label=label)
        return BaseResponse(data=[email.model_dump(mode="json") for email in emails])


@outlook_router.get(
    "/emails/search",
    status_code=status.HTTP_200_OK,
    name="Search Outlook emails",
    description="Search emails in Outlook inbox",
    operation_id="search_outlook_emails",
)
async def search_emails(
    query: str = Query(..., description="Outlook search query string"),
    user_id: Optional[str] = Query(None, description="The app-level user ID"),
    limit: int = Query(10, description="Maximum number of emails to return"),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> BaseResponse[List[dict]]:
    token = get_access_token(credentials)
    async with async_session() as session:
        provider = OutlookProvider(session, access_token=token)
        emails = await provider.search_emails(user_id=user_id, query=query, limit=limit)
        return BaseResponse(data=[email.model_dump(mode="json") for email in emails])


@outlook_router.get(
    "/emails/{message_id}",
    status_code=status.HTTP_200_OK,
    name="Get Outlook email detail",
    description="Get a single Outlook email by message ID",
    operation_id="get_outlook_email",
)
async def get_email(
    message_id: str,
    user_id: Optional[str] = Query(None, description="The app-level user ID"),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> BaseResponse[dict]:
    token = get_access_token(credentials)
    async with async_session() as session:
        provider = OutlookProvider(session, access_token=token)
        email = await provider.get_email(user_id=user_id, message_id=message_id)
        return BaseResponse(data=email.model_dump(mode="json"))


@outlook_router.get(
    "/threads/{thread_id}",
    status_code=status.HTTP_200_OK,
    name="Get complete Outlook email thread",
    description="Get a complete Outlook email conversation thread with all messages for full thread summarization",
    operation_id="get_outlook_thread",
)
async def get_outlook_thread(
    thread_id: str,
    user_id: Optional[str] = Query(None, description="The app-level user ID"),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> BaseResponse[dict]:
    token = get_access_token(credentials)
    async with async_session() as session:
        provider = OutlookProvider(session, access_token=token)
        thread = await provider.get_thread(user_id=user_id, thread_id=thread_id)
        return BaseResponse(data=thread.model_dump(mode="json"))


@outlook_router.post(
    "/emails/send",
    status_code=status.HTTP_200_OK,
    name="Send Outlook email",
    description="Send an email from the user's Outlook account",
    operation_id="send_outlook_email",
)
async def send_email(
    request: SendOutlookEmailRequest,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> BaseResponse[dict]:
    token = get_access_token(credentials)
    async with async_session() as session:
        provider = OutlookProvider(session, access_token=token)
        message_id = await provider.send_email(
            user_id=request.user_id,
            to=request.to,
            subject=request.subject,
            body=request.body,
            cc=request.cc,
            bcc=request.bcc,
        )
        return BaseResponse(data={"message_id": message_id, "status": "sent"})


@outlook_router.post(
    "/emails/{message_id}/read",
    status_code=status.HTTP_200_OK,
    name="Mark Outlook email as read",
    description="Mark an Outlook email as read",
    operation_id="mark_outlook_read",
)
async def mark_read(
    message_id: str,
    request: MarkReadRequest,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> BaseResponse[dict]:
    token = get_access_token(credentials)
    async with async_session() as session:
        provider = OutlookProvider(session, access_token=token)
        await provider.mark_read(user_id=request.user_id, message_id=message_id)
        return BaseResponse(data={"success": True})


@outlook_router.post(
    "/emails/{message_id}/unread",
    status_code=status.HTTP_200_OK,
    name="Mark Outlook email as unread",
    description="Mark an Outlook email as unread",
    operation_id="mark_outlook_unread",
)
async def mark_unread(
    message_id: str,
    request: MarkReadRequest,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> BaseResponse[dict]:
    token = get_access_token(credentials)
    async with async_session() as session:
        provider = OutlookProvider(session, access_token=token)
        await provider.mark_unread(user_id=request.user_id, message_id=message_id)
        return BaseResponse(data={"success": True})


@outlook_router.get(
    "/labels",
    status_code=status.HTTP_200_OK,
    name="List Outlook mail folders",
    description="List all Outlook mail folders",
    operation_id="list_outlook_folders",
)
async def list_labels(
    user_id: Optional[str] = Query(None, description="The app-level user ID"),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> BaseResponse[List[str]]:
    token = get_access_token(credentials)
    async with async_session() as session:
        provider = OutlookProvider(session, access_token=token)
        folders = await provider.list_labels(user_id=user_id)
        return BaseResponse(data=folders)


@outlook_router.post(
    "/emails/{message_id}/reply",
    status_code=status.HTTP_200_OK,
    name="Reply to Outlook email",
    description="Reply to an existing Outlook email thread",
    operation_id="reply_to_outlook_email",
)
async def reply_to_email(
    message_id: str,
    request: ReplyOutlookEmailRequest,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> BaseResponse[dict]:
    token = get_access_token(credentials)
    async with async_session() as session:
        provider = OutlookProvider(session, access_token=token)
        sent_id = await provider.reply_to_email(
            user_id=request.user_id, message_id=message_id, body=request.body
        )
        return BaseResponse(data={"message_id": sent_id, "status": "sent"})


@outlook_router.delete(
    "/emails/{message_id}",
    status_code=status.HTTP_200_OK,
    name="Delete Outlook email",
    description="Move an Outlook email to deleted items",
    operation_id="delete_outlook_email",
)
async def delete_email(
    message_id: str,
    user_id: Optional[str] = Query(None, description="The app-level user ID"),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> BaseResponse[dict]:
    token = get_access_token(credentials)
    async with async_session() as session:
        provider = OutlookProvider(session, access_token=token)
        await provider.delete_email(user_id=user_id, message_id=message_id)
        return BaseResponse(data={"success": True})
