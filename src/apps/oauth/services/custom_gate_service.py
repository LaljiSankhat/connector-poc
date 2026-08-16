from __future__ import annotations

from datetime import datetime, timedelta, timezone
from fastapi import Depends
from jose import jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.oauth.models.allowed_user import AllowedUser
from src.config import settings
from src.core.db import db_session
from src.core.exceptions import UnauthorizedError


class CustomGateService:
    def __init__(self, session: AsyncSession = Depends(db_session)) -> None:
        self.session = session
        self.jwt_secret = settings.CUSTOM_OAUTH_JWT_SECRET
        self.algorithm = "HS256"

    async def check_email_allowed(self, email: str) -> bool:
        # If the allowlist table check is explicitly disabled, allow all emails
        if not getattr(settings, "CUSTOM_OAUTH_ALLOWED_USERS_TABLE_ENABLED", True):
            return True

        stmt = select(AllowedUser).where(
            AllowedUser.email == email.lower().strip(),
            AllowedUser.is_active == True
        )
        result = await self.session.execute(stmt)
        user = result.scalar_one_or_none()
        return user is not None

    def issue_token(self, email: str) -> str:
        now = datetime.now(timezone.utc)
        payload = {
            "email": email.lower().strip(),
            "iat": now,
            "exp": now + timedelta(seconds=settings.CUSTOM_OAUTH_SESSION_TTL_SECONDS)
        }
        return jwt.encode(payload, self.jwt_secret, algorithm=self.algorithm)

    async def verify_gate(self, token: str) -> dict:
        try:
            payload = jwt.decode(token, self.jwt_secret, algorithms=[self.algorithm])
            email = payload.get("email")
            if not email:
                raise UnauthorizedError("Invalid token payload")
            
            # Re-verify that user is still allowed/active in the DB
            is_allowed = await self.check_email_allowed(email)
            if not is_allowed:
                raise UnauthorizedError("User is no longer authorized")

            return payload
        except Exception as e:
            raise UnauthorizedError(f"Verification failed: {str(e)}")
