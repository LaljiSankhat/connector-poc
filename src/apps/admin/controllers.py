from __future__ import annotations

from typing import Annotated
from fastapi import APIRouter, Depends, Header, status
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.oauth.models.allowed_user import AllowedUser
from src.apps.admin.schemas import AllowedUserCreate, AllowedUserUpdate, AllowedUserResponse
from src.core.db import db_session
from src.core.exceptions import UnauthorizedError, NotFoundError, AlreadyExistsError
from src.config import settings
from src.core.utils.schema import BaseResponse

admin_router = APIRouter(prefix="/admin/users", tags=["Admin Allowed Users"])


async def verify_admin_secret(
    x_admin_secret: Annotated[str | None, Header(description="Admin secret key")] = None
) -> None:
    if not x_admin_secret or x_admin_secret != settings.CUSTOM_OAUTH_ADMIN_KEY:
        raise UnauthorizedError("Invalid admin secret")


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
    email_clean = payload.email.lower().strip()
    
    # Check if already exists
    stmt = select(AllowedUser).where(AllowedUser.email == email_clean)
    result = await session.execute(stmt)
    if result.scalar_one_or_none():
        raise AlreadyExistsError("User email is already on the allowlist")

    user = AllowedUser(
        email=email_clean,
        is_active=payload.is_active,
        notes=payload.notes,
    )
    session.add(user)
    await session.flush()

    return BaseResponse(
        data=AllowedUserResponse(
            id=user.id,
            email=user.email,
            is_active=user.is_active,
            notes=user.notes,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )
    )


@admin_router.get(
    "",
    response_model=BaseResponse[list[AllowedUserResponse]],
    dependencies=[Depends(verify_admin_secret)],
)
async def list_allowed_users(
    session: Annotated[AsyncSession, Depends(db_session)]
):
    stmt = select(AllowedUser).order_by(AllowedUser.created_at.desc())
    result = await session.execute(stmt)
    users = result.scalars().all()

    return BaseResponse(
        data=[
            AllowedUserResponse(
                id=u.id,
                email=u.email,
                is_active=u.is_active,
                notes=u.notes,
                created_at=u.created_at,
                updated_at=u.updated_at,
            )
            for u in users
        ]
    )


@admin_router.get(
    "/{email}",
    response_model=BaseResponse[AllowedUserResponse],
    dependencies=[Depends(verify_admin_secret)],
)
async def get_allowed_user(
    email: str,
    session: Annotated[AsyncSession, Depends(db_session)]
):
    stmt = select(AllowedUser).where(AllowedUser.email == email.lower().strip())
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()
    if not user:
        raise NotFoundError("User not found on the allowlist")

    return BaseResponse(
        data=AllowedUserResponse(
            id=user.id,
            email=user.email,
            is_active=user.is_active,
            notes=user.notes,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )
    )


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
    stmt = select(AllowedUser).where(AllowedUser.email == email.lower().strip())
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()
    if not user:
        raise NotFoundError("User not found on the allowlist")

    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.notes is not None:
        user.notes = payload.notes

    await session.flush()

    return BaseResponse(
        data=AllowedUserResponse(
            id=user.id,
            email=user.email,
            is_active=user.is_active,
            notes=user.notes,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )
    )


@admin_router.delete(
    "/{email}",
    response_model=BaseResponse[dict],
    dependencies=[Depends(verify_admin_secret)],
)
async def delete_allowed_user(
    email: str,
    session: Annotated[AsyncSession, Depends(db_session)]
):
    stmt = delete(AllowedUser).where(AllowedUser.email == email.lower().strip())
    result = await session.execute(stmt)
    if result.rowcount == 0:
        raise NotFoundError("User not found on the allowlist")
    
    return BaseResponse(data={"message": "User removed from allowlist successfully"})
