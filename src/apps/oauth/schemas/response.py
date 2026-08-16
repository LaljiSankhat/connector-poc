from __future__ import annotations

from datetime import datetime
from uuid import UUID

from src.core.utils.schema import CamelCaseModel


class OAuthConnectionResponse(CamelCaseModel):
    id: UUID
    user_id: str
    provider: str
    provider_account_email: str
    scopes_granted: list[str] | None
    connected_at: datetime
    last_used_at: datetime | None


class OAuthStartResponse(CamelCaseModel):
    auth_url: str


class OAuthCallbackResponse(CamelCaseModel):
    message: str
    email: str


class ConnectedAccountInfo(CamelCaseModel):
    provider: str
    provider_account_email: str
    connected_at: datetime
    last_used_at: datetime | None


class UserInfoResponse(CamelCaseModel):
    user_id: str
    connected_accounts: list[ConnectedAccountInfo]

