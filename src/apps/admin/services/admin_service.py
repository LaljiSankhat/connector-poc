from __future__ import annotations

from typing import Sequence
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.oauth.models.allowed_user import AllowedUser
from src.apps.admin.schemas import AllowedUserCreate, AllowedUserUpdate
from src.core.exceptions import NotFoundError, AlreadyExistsError


class AdminService:
    async def add_allowed_user(self, session: AsyncSession, payload: AllowedUserCreate) -> AllowedUser:
        email_clean = payload.email.lower().strip()
        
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
        return user

    async def list_allowed_users(self, session: AsyncSession) -> Sequence[AllowedUser]:
        stmt = select(AllowedUser).order_by(AllowedUser.created_at.desc())
        result = await session.execute(stmt)
        return result.scalars().all()

    async def get_allowed_user(self, session: AsyncSession, email: str) -> AllowedUser:
        stmt = select(AllowedUser).where(AllowedUser.email == email.lower().strip())
        result = await session.execute(stmt)
        user = result.scalar_one_or_none()
        if not user:
            raise NotFoundError("User not found on the allowlist")
        return user

    async def update_allowed_user(self, session: AsyncSession, email: str, payload: AllowedUserUpdate) -> AllowedUser:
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
        return user

    async def delete_allowed_user(self, session: AsyncSession, email: str) -> bool:
        stmt = delete(AllowedUser).where(AllowedUser.email == email.lower().strip())
        result = await session.execute(stmt)
        if result.rowcount == 0:
            raise NotFoundError("User not found on the allowlist")
        return True
