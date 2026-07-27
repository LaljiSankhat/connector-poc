from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from src.config import settings


class CustomOAuthService:
    # Class-level dictionary for in-memory session store across requests
    _sessions: dict[str, dict[str, Any]] = {}

    @classmethod
    def verify_admin_key(cls, key: str) -> bool:
        if not key or not settings.CUSTOM_OAUTH_ADMIN_KEY:
            return False
        return secrets.compare_digest(key.strip(), settings.CUSTOM_OAUTH_ADMIN_KEY.strip())

    @classmethod
    def create_session(
        cls,
        user_id: str | None = None,
        original_state: str | None = None,
        redirect_uri: str | None = None,
        response_type: str | None = None,
        client_id: str | None = None,
        scope: str | None = None,
    ) -> str:
        cls._cleanup_expired()
        token = secrets.token_urlsafe(32)
        ttl = settings.CUSTOM_OAUTH_SESSION_TTL_SECONDS
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=ttl)
        cls._sessions[token] = {
            "user_id": user_id,
            "original_state": original_state,
            "redirect_uri": redirect_uri,
            "response_type": response_type,
            "client_id": client_id,
            "scope": scope,
            "expires_at": expires_at,
        }
        return token

    @classmethod
    def get_session(cls, token: str) -> dict[str, Any] | None:
        cls._cleanup_expired()
        session_data = cls._sessions.get(token)
        if not session_data:
            return None
        if datetime.now(timezone.utc) > session_data["expires_at"]:
            cls._sessions.pop(token, None)
            return None
        return session_data

    @classmethod
    def revoke_session(cls, token: str) -> None:
        cls._sessions.pop(token, None)

    @classmethod
    def _cleanup_expired(cls) -> None:
        now = datetime.now(timezone.utc)
        expired_keys = [k for k, v in cls._sessions.items() if now > v["expires_at"]]
        for k in expired_keys:
            cls._sessions.pop(k, None)
