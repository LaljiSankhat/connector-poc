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


class MicrosoftOAuthService:
    SCOPES = [
        "https://graph.microsoft.com/Mail.Read",
        "https://graph.microsoft.com/Mail.ReadWrite",
        "https://graph.microsoft.com/Mail.Send",
        "offline_access",
        "User.Read",
    ]

    def __init__(self) -> None:
        self.client_id = settings.MICROSOFT_CLIENT_ID
        self.client_secret = settings.MICROSOFT_CLIENT_SECRET
        self.tenant_id = settings.MICROSOFT_TENANT_ID or "common"
        self.redirect_uri = settings.MICROSOFT_REDIRECT_URI

    def build_auth_url(self, user_id: str) -> str:
        state = base64.urlsafe_b64encode(
            json.dumps({"user_id": user_id, "nonce": secrets.token_hex(16)}).encode()
        ).decode()
        params = {
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "response_type": "code",
            "scope": " ".join(self.SCOPES),
            "response_mode": "query",
            "state": state,
            "prompt": "select_account",
        }
        return f"https://login.microsoftonline.com/{self.tenant_id}/oauth2/v2.0/authorize?{urlencode(params)}"

    async def handle_callback(self, session: AsyncSession, code: str, state: str, redirect_uri: str | None = None, user_id: str | None = None) -> OAuthConnection:
        if not user_id:
            try:
                state_data = json.loads(base64.urlsafe_b64decode(state + "==").decode())
                user_id = state_data.get("user_id")
            except Exception:
                pass

        token_data = await self._exchange_code_for_tokens(code, redirect_uri=redirect_uri)

        access_token = token_data["access_token"]
        refresh_token = token_data.get("refresh_token")
        scopes = token_data.get("scope", "").split()

        profile_email = await self._get_microsoft_profile(access_token)

        if not user_id:
            user_id = profile_email

        result = await session.execute(
            select(OAuthConnection).where(
                OAuthConnection.user_id == user_id,
                OAuthConnection.provider == ProviderType.OUTLOOK,
            )
        )
        connection = result.scalar_one_or_none()

        expiry = (datetime.now(timezone.utc) + timedelta(seconds=token_data.get("expires_in", 3600))).replace(tzinfo=None)

        if connection:
            connection.provider_account_email = profile_email
            connection.access_token = access_token
            connection.token_expiry = expiry
            connection.scopes_granted = json.dumps(scopes)
            connection.last_used_at = datetime.now(timezone.utc).replace(tzinfo=None)
            if refresh_token:
                connection.encrypted_refresh_token = encrypt(refresh_token)
        else:
            if not refresh_token:
                raise ValueError("No refresh_token received from Microsoft. Make sure offline_access scope is requested.")
            connection = OAuthConnection(
                user_id=user_id,
                provider=ProviderType.OUTLOOK,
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
                f"https://login.microsoftonline.com/{self.tenant_id}/oauth2/v2.0/token",
                data={
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "code": code,
                    "grant_type": "authorization_code",
                    "redirect_uri": redirect_uri or self.redirect_uri,
                    "scope": " ".join(self.SCOPES),
                },
            )
            response.raise_for_status()
            return response.json()

    async def _get_microsoft_profile(self, access_token: str) -> str:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://graph.microsoft.com/v1.0/me",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            response.raise_for_status()
            data = response.json()
            return data.get("mail") or data.get("userPrincipalName")
