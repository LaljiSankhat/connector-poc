from __future__ import annotations

from typing import Annotated
from fastapi import APIRouter, Depends, Header, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.admin.schemas import AllowedUserCreate, AllowedUserUpdate, AllowedUserResponse
from src.apps.admin.services.admin_service import AdminService
from src.core.db import db_session
from src.core.exceptions import UnauthorizedError
from src.config import settings
from src.core.utils.schema import BaseResponse

admin_router = APIRouter(prefix="/admin/users", tags=["Admin Allowed Users"])


async def verify_admin_secret(
    x_admin_secret: Annotated[str | None, Header(description="Admin secret key")] = None
) -> None:
    if not x_admin_secret or x_admin_secret != settings.CUSTOM_OAUTH_ADMIN_KEY:
        raise UnauthorizedError("Invalid admin secret key")


def _user_to_response(user) -> AllowedUserResponse:
    return AllowedUserResponse(
        id=user.id,
        email=user.email,
        is_active=user.is_active,
        notes=user.notes,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


@admin_router.post(
    "",
    response_model=BaseResponse[AllowedUserResponse],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_admin_secret)],
)
async def add_allowed_user(
    payload: AllowedUserCreate,
    session: Annotated[AsyncSession, Depends(db_session)]
):
    service = AdminService()
    user = await service.add_allowed_user(session, payload)
    return BaseResponse(data=_user_to_response(user))


@admin_router.get(
    "",
    response_model=BaseResponse[list[AllowedUserResponse]],
    dependencies=[Depends(verify_admin_secret)],
)
async def list_allowed_users(
    session: Annotated[AsyncSession, Depends(db_session)]
):
    service = AdminService()
    users = await service.list_allowed_users(session)
    return BaseResponse(data=[_user_to_response(u) for u in users])


@admin_router.get(
    "/{email}",
    response_model=BaseResponse[AllowedUserResponse],
    dependencies=[Depends(verify_admin_secret)],
)
async def get_allowed_user(
    email: str,
    session: Annotated[AsyncSession, Depends(db_session)]
):
    service = AdminService()
    user = await service.get_allowed_user(session, email)
    return BaseResponse(data=_user_to_response(user))


@admin_router.patch(
    "/{email}",
    response_model=BaseResponse[AllowedUserResponse],
    dependencies=[Depends(verify_admin_secret)],
)
async def update_allowed_user(
    email: str,
    payload: AllowedUserUpdate,
    session: Annotated[AsyncSession, Depends(db_session)]
):
    service = AdminService()
    user = await service.update_allowed_user(session, email, payload)
    return BaseResponse(data=_user_to_response(user))


@admin_router.delete(
    "/{email}",
    response_model=BaseResponse[dict],
    dependencies=[Depends(verify_admin_secret)],
)
async def delete_allowed_user(
    email: str,
    session: Annotated[AsyncSession, Depends(db_session)]
):
    service = AdminService()
    await service.delete_allowed_user(session, email)
    return BaseResponse(data={"message": "User removed from allowlist successfully"})
