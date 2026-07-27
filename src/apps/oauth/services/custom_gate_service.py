from __future__ import annotations

from typing import Annotated
from jose import jwt, JWTError
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi import Depends
from src.config import settings
from src.core.db import db_session
from src.core.exceptions import ForbiddenError, UnauthorizedError
from src.constants import CUSTOM_AUTH_REQUIRED


class CustomGateService:
    """Verifies that a user has passed the CustomOAuthService gate."""

    def __init__(self, session: Annotated[AsyncSession, Depends(db_session)]) -> None:
        self.session = session

    async def verify_gate(self, token: str) -> str:
        """
        Decode the custom OAuth access token and confirm the email
        exists and is active in the custom_oauth_allowed_users table.

        Returns the verified email string.
        Raises ForbiddenError/UnauthorizedError if not verified.
        """
        try:
            payload = jwt.decode(
                token,
                settings.CUSTOM_OAUTH_JWT_SECRET,
                algorithms=["HS256"],
            )
            email = payload.get("email")
            if not email:
                raise UnauthorizedError("Token missing email claim.")
        except JWTError as e:
            raise UnauthorizedError("Invalid or expired custom auth token.") from e

        if settings.CUSTOM_OAUTH_ALLOWED_USERS_TABLE_ENABLED:
            # Query the table in the shared database using raw SQL to avoid metadata pollution
            query = text(
                "SELECT is_active FROM custom_oauth_allowed_users WHERE email = :email"
            )
            result = await self.session.execute(query, {"email": email})
            row = result.first()
            if not row:
                raise ForbiddenError(CUSTOM_AUTH_REQUIRED)
            if not row[0]:
                raise ForbiddenError("Your access has been deactivated.")

        return email
