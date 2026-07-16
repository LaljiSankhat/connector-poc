from __future__ import annotations

import json
import secrets
from datetime import datetime, timedelta, timezone

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.oauth.models.oauth_connection import OAuthConnection
from core.types import ProviderType
from core.utils.encryption import decrypt, encrypt
from src.config import settings


class OAuthService:
    SCOPES = [
        "https://www.googleapis.com/auth/gmail.readonly",
        "https://www.googleapis.com/auth/gmail.send",
        "https://www.googleapis.com/auth/gmail.modify",
        "https://www.googleapis.com/auth/gmail.labels",
    ]

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.client_id = settings.GOOGLE_CLIENT_ID
        self.client_secret = settings.GOOGLE_CLIENT_SECRET
        self.redirect_uri = settings.GOOGLE_REDIRECT_URI

    def build_auth_url(self, user_id: str) -> str:
        import base64
        state = base64.urlsafe_b64encode(
            json.dumps({"user_id": user_id, "nonce": secrets.token_hex(16)}).encode()
        ).decode()
        params = {
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "response_type": "code",
            "scope": " ".join(self.SCOPES),
            "access_type": "offline",
            "prompt": "consent",
            "state": state,
        }
        query = "&".join(f"{k}={v}" for k, v in params.items())
        return f"https://accounts.google.com/o/oauth2/v2/auth?{query}"

    async def handle_callback(self, code: str, state: str) -> OAuthConnection:
        import base64

        try:
            state_data = json.loads(base64.urlsafe_b64decode(state).decode())
            user_id = state_data["user_id"]
        except Exception as e:
            raise ValueError(f"Invalid OAuth state: {e}")

        token_data = await self._exchange_code_for_tokens(code)

        access_token = token_data["access_token"]
        refresh_token = token_data["refresh_token"]
        expiry = datetime.fromtimestamp(token_data["expires_in"], tz=timezone.utc)

        scopes = token_data.get("scope", "").split()

        profile_email = await self._get_gmail_profile(access_token)

        encrypted_refresh = encrypt(refresh_token)

        connection = OAuthConnection(
            user_id=user_id,
            provider=ProviderType.GMAIL,
            provider_account_email=profile_email,
            encrypted_refresh_token=encrypted_refresh,
            access_token=access_token,
            token_expiry=datetime.now(timezone.utc) + timedelta(seconds=token_data["expires_in"]),
            scopes_granted=json.dumps(scopes),
            last_used_at=datetime.now(timezone.utc),
        )

        self.session.add(connection)
        await self.session.commit()
        await self.session.refresh(connection)

        return connection

    async def _exchange_code_for_tokens(self, code: str) -> dict:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "code": code,
                    "grant_type": "authorization_code",
                    "redirect_uri": self.redirect_uri,
                },
            )
            response.raise_for_status()
            return response.json()

    async def _get_gmail_profile(self, access_token: str) -> str:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://gmail.googleapis.com/gmail/v1/users/me/profile",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            response.raise_for_status()
            data = response.json()
            return data["emailAddress"]

    async def list_connections(self, user_id: str) -> list[OAuthConnection]:
        result = await self.session.execute(
            select(OAuthConnection).where(OAuthConnection.user_id == user_id)
        )
        return list(result.scalars().all())

    async def get_connection(self, user_id: str, provider: str = ProviderType.GMAIL) -> OAuthConnection | None:
        result = await self.session.execute(
            select(OAuthConnection).where(
                OAuthConnection.user_id == user_id,
                OAuthConnection.provider == provider,
            )
        )
        return result.scalar_one_or_none()

    async def delete_connection(self, connection_id: str, user_id: str) -> bool:
        result = await self.session.execute(
            select(OAuthConnection).where(
                OAuthConnection.id == connection_id,
                OAuthConnection.user_id == user_id,
            )
        )
        connection = result.scalar_one_or_none()
        if not connection:
            return False

        try:
            await self._revoke_google_token(connection.encrypted_refresh_token)
        except Exception:
            pass

        await self.session.delete(connection)
        await self.session.commit()
        return True

    async def _revoke_google_token(self, encrypted_token: str) -> None:
        token = decrypt(encrypted_token)
        async with httpx.AsyncClient() as client:
            await client.post(
                "https://oauth2.googleapis.com/revoke",
                data={"token": token},
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
