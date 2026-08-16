from __future__ import annotations

import base64
import json
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.oauth.models.oauth_connection import OAuthConnection
from src.core.types import ProviderType
from src.core.utils.encryption import decrypt, encrypt
from src.config import settings


class OAuthService:
    SCOPES = [
        "openid",
        "https://www.googleapis.com/auth/userinfo.email",
        "https://www.googleapis.com/auth/userinfo.profile",
        "https://www.googleapis.com/auth/gmail.readonly",
        "https://www.googleapis.com/auth/gmail.send",
        "https://www.googleapis.com/auth/gmail.modify",
        "https://www.googleapis.com/auth/gmail.labels",
    ]

    def __init__(self) -> None:
        self.client_id = settings.GOOGLE_CLIENT_ID
        self.client_secret = settings.GOOGLE_CLIENT_SECRET
        self.redirect_uri = settings.GOOGLE_REDIRECT_URI

    def build_auth_url(self, user_id: str) -> str:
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
        return f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"


    async def handle_callback(self, session: AsyncSession, code: str, state: str, redirect_uri: str | None = None, user_id: str | None = None) -> OAuthConnection:
        if not user_id:
            try:
                state_data = json.loads(base64.urlsafe_b64decode(state + "==").decode())
                user_id = state_data.get("user_id")
            except Exception:
                # Fallback if state is an opaque string from ChatGPT or elsewhere
                pass

        token_data = await self._exchange_code_for_tokens(code, redirect_uri=redirect_uri)

        access_token = token_data["access_token"]
        refresh_token = token_data.get("refresh_token")

        scopes = token_data.get("scope", "").split()

        profile_email = await self._get_gmail_profile(access_token)

        if not user_id:
            user_id = profile_email

        # Check for existing connection and update, or create new
        result = await session.execute(
            select(OAuthConnection).where(
                OAuthConnection.user_id == user_id,
                OAuthConnection.provider == ProviderType.GMAIL,
            )
        )
        connection = result.scalar_one_or_none()

        expiry = (datetime.now(timezone.utc) + timedelta(seconds=token_data.get("expires_in", 3600))).replace(tzinfo=None)

        if connection:
            # Update existing connection
            connection.provider_account_email = profile_email
            connection.access_token = access_token
            connection.token_expiry = expiry
            connection.scopes_granted = json.dumps(scopes)
            connection.last_used_at = datetime.now(timezone.utc).replace(tzinfo=None)
            if refresh_token:
                connection.encrypted_refresh_token = encrypt(refresh_token)
        else:
            if not refresh_token:
                raise ValueError("No refresh_token received from Google. Make sure prompt=consent and access_type=offline are set.")
            connection = OAuthConnection(
                user_id=user_id,
                provider=ProviderType.GMAIL,
                provider_account_email=profile_email,
                encrypted_refresh_token=encrypt(refresh_token),
                access_token=access_token,
                token_expiry=expiry,
                scopes_granted=json.dumps(scopes),
                last_used_at=datetime.now(timezone.utc).replace(tzinfo=None),
            )
            session.add(connection)

        await session.flush()
        await session.refresh(connection)

        return connection

    async def _exchange_code_for_tokens(self, code: str, redirect_uri: str | None = None) -> dict:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "code": code,
                    "grant_type": "authorization_code",
                    "redirect_uri": redirect_uri or self.redirect_uri,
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

    async def list_connections(self, session: AsyncSession, user_id: str) -> list[OAuthConnection]:
        result = await session.execute(
            select(OAuthConnection).where(OAuthConnection.user_id == user_id)
        )
        return list(result.scalars().all())

    async def get_connection(self, session: AsyncSession, user_id: str, provider: str = ProviderType.GMAIL) -> OAuthConnection | None:
        result = await session.execute(
            select(OAuthConnection).where(
                OAuthConnection.user_id == user_id,
                OAuthConnection.provider == provider,
            )
        )
        return result.scalar_one_or_none()

    async def delete_connection(self, session: AsyncSession, connection_id: str, user_id: str) -> bool:
        result = await session.execute(
            select(OAuthConnection).where(
                OAuthConnection.id == connection_id,
                OAuthConnection.user_id == user_id,
            )
        )
        connection = result.scalar_one_or_none()
        if not connection:
            return False

        # Revoke token at the provider (best-effort, continue if it fails)
        try:
            if connection.provider == ProviderType.GMAIL:
                await self._revoke_google_token(connection.encrypted_refresh_token)
            elif connection.provider == ProviderType.OUTLOOK:
                await self._revoke_microsoft_token(connection.encrypted_refresh_token)
        except Exception:
            pass

        await session.delete(connection)
        await session.flush()
        return True

    async def _revoke_google_token(self, encrypted_token: str) -> None:
        token = decrypt(encrypted_token)
        async with httpx.AsyncClient() as client:
            await client.post(
                "https://oauth2.googleapis.com/revoke",
                data={"token": token},
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )

    async def _revoke_microsoft_token(self, encrypted_token: str) -> None:
        """Revoke a Microsoft refresh token at login.microsoftonline.com."""
        token = decrypt(encrypted_token)
        async with httpx.AsyncClient() as client:
            await client.post(
                f"https://login.microsoftonline.com/{self.tenant_id}/oauth2/v2.0/revoke",
                data={"token": token},
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )

    async def revoke_all_connections(self, session: AsyncSession, user_id: str) -> int:
        """Revoke ALL OAuth tokens for a user at the provider and delete from DB.

        Best-effort: if a provider's revoke endpoint fails, the DB record is
        still deleted. Returns the number of connections revoked.
        """
        import logging
        logger = logging.getLogger(__name__)

        result = await session.execute(
            select(OAuthConnection).where(OAuthConnection.user_id == user_id)
        )
        connections = list(result.scalars().all())
        deleted_count = 0

        for conn in connections:
            # Revoke token at the provider first (best-effort)
            try:
                if conn.provider == ProviderType.GMAIL:
                    await self._revoke_google_token(conn.encrypted_refresh_token)
                elif conn.provider == ProviderType.OUTLOOK:
                    await self._revoke_microsoft_token(conn.encrypted_refresh_token)
            except Exception:
                logger.warning(
                    f"Failed to revoke token for connection {conn.id} "
                    f"(provider={conn.provider}, user={user_id}). "
                    f"Will still delete from DB."
                )

            await session.delete(conn)
            deleted_count += 1

        await session.flush()
        return deleted_count
