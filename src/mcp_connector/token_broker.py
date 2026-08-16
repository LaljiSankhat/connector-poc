from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.oauth.models.oauth_connection import OAuthConnection
from src.core.types import ProviderType
from src.core.utils.encryption import decrypt
from src.config import settings


class TokenBroker:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.client_id = settings.GOOGLE_CLIENT_ID
        self.client_secret = settings.GOOGLE_CLIENT_SECRET

    async def get_connection(self, user_id: str, provider: ProviderType) -> OAuthConnection | None:
        result = await self.session.execute(
            select(OAuthConnection).where(
                OAuthConnection.user_id == user_id,
                OAuthConnection.provider == provider,
            )
        )
        return result.scalar_one_or_none()

    async def get_valid_access_token(self, user_id: str, provider: ProviderType) -> str:
        connection = await self.get_connection(user_id, provider)
        if not connection:
            raise PermissionError(f"No {provider} connection found for user {user_id}")

        if connection.token_expiry:
            expiry = connection.token_expiry.replace(tzinfo=None) if connection.token_expiry.tzinfo else connection.token_expiry
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            if expiry > now and connection.access_token:
                return connection.access_token

        return await self._refresh(connection)

    async def _refresh(self, connection: OAuthConnection) -> str:
        refresh_token = decrypt(connection.encrypted_refresh_token)

        if connection.provider == ProviderType.OUTLOOK:
            token_url = f"https://login.microsoftonline.com/{settings.MICROSOFT_TENANT_ID or 'common'}/oauth2/v2.0/token"
            data = {
                "client_id": settings.MICROSOFT_CLIENT_ID,
                "client_secret": settings.MICROSOFT_CLIENT_SECRET,
                "refresh_token": refresh_token,
                "grant_type": "refresh_token",
            }
        else:
            token_url = "https://oauth2.googleapis.com/token"
            data = {
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "refresh_token": refresh_token,
                "grant_type": "refresh_token",
            }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                token_url,
                data=data,
            )

        if response.status_code == 400:
            raise PermissionError(f"Token refresh failed for {connection.provider}. Please reconnect your account.")

        response.raise_for_status()
        token_data = response.json()


        connection.access_token = token_data["access_token"]
        connection.token_expiry = (datetime.now(timezone.utc) + timedelta(
            seconds=token_data.get("expires_in", 3600)
        )).replace(tzinfo=None)
        connection.last_used_at = datetime.now(timezone.utc).replace(tzinfo=None)

        if "refresh_token" in token_data:
            connection.encrypted_refresh_token = __import__(
                "src.core.utils.encryption", fromlist=["encrypt"]
            ).encrypt(token_data["refresh_token"])

        await self.session.flush()
        return connection.access_token