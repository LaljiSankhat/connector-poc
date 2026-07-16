from __future__ import annotations

import json
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.oauth.models.oauth_connection import OAuthConnection
from src.apps.oauth.schemas.request import ConnectionDeleteRequest
from src.apps.oauth.schemas.response import (
    OAuthCallbackResponse,
    OAuthConnectionResponse,
    OAuthStartResponse,
)
from src.apps.oauth.services.oauth_service import OAuthService
from src.core.db import db_session
from src.core.utils.schema import BaseResponse, SuccessResponse

oauth_router = APIRouter(prefix="/auth", tags=["OAuth"])


def _connection_to_response(conn: OAuthConnection) -> OAuthConnectionResponse:
    scopes = []
    if conn.scopes_granted:
        try:
            scopes = json.loads(conn.scopes_granted)
        except Exception:
            scopes = []
    return OAuthConnectionResponse(
        id=conn.id,
        user_id=conn.user_id,
        provider=conn.provider,
        provider_account_email=conn.provider_account_email,
        scopes_granted=scopes,
        connected_at=conn.created_at,
        last_used_at=conn.last_used_at,
    )


@oauth_router.get(
    "/google/start",
    status_code=status.HTTP_200_OK,
    name="Start Google OAuth",
    description="Get the Google OAuth URL for a user",
    operation_id="start_google_oauth",
)
async def start_google_oauth(
    user_id: Annotated[str, Query(description="The app-level user ID")],
) -> BaseResponse[OAuthStartResponse]:
    service = OAuthService()
    auth_url = service.build_auth_url(user_id)
    return BaseResponse(data=OAuthStartResponse(auth_url=auth_url))


@oauth_router.get(
    "/google/callback",
    status_code=status.HTTP_200_OK,
    name="Google OAuth Callback",
    description="Handle the Google OAuth callback",
    operation_id="google_oauth_callback",
)
async def google_callback(
    code: Annotated[str, Query()],
    state: Annotated[str, Query()],
    session: Annotated[AsyncSession, Depends(db_session)],
) -> BaseResponse[OAuthCallbackResponse]:
    service = OAuthService()
    connection = await service.handle_callback(session, code, state)
    return BaseResponse(
        data=OAuthCallbackResponse(
            message="Gmail connected successfully",
            email=connection.provider_account_email,
        )
    )


@oauth_router.get(
    "/connections",
    status_code=status.HTTP_200_OK,
    name="List connections",
    description="List all OAuth connections for a user",
    operation_id="list_connections",
)
async def list_connections(
    user_id: Annotated[str, Query(description="The app-level user ID")],
    session: Annotated[AsyncSession, Depends(db_session)],
) -> BaseResponse[list[OAuthConnectionResponse]]:
    service = OAuthService()
    connections = await service.list_connections(session, user_id)
    data = [_connection_to_response(c) for c in connections]
    return BaseResponse(data=data)


@oauth_router.delete(
    "/connections/{connection_id}",
    status_code=status.HTTP_200_OK,
    name="Delete connection",
    description="Revoke and delete an OAuth connection",
    operation_id="delete_connection",
)
async def delete_connection(
    connection_id: UUID,
    user_id: Annotated[str, Query(description="The app-level user ID")],
    session: Annotated[AsyncSession, Depends(db_session)],
) -> BaseResponse[SuccessResponse]:
    service = OAuthService()
    deleted = await service.delete_connection(session, str(connection_id), user_id)
    if not deleted:
        return BaseResponse(
            status="error",
            code=404,
            data=SuccessResponse(message="Connection not found"),
        )
    return BaseResponse(data=SuccessResponse(message="Connection deleted successfully"))
