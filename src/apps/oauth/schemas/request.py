from __future__ import annotations

from src.core.utils.schema import CamelCaseModel


class OAuthStartRequest(CamelCaseModel):
    user_id: str


class ConnectionDeleteRequest(CamelCaseModel):
    connection_id: str


class CustomOAuthVerifyRequest(CamelCaseModel):
    admin_key: str
    user_id: str | None = None
    original_state: str | None = None
    redirect_uri: str | None = None
    response_type: str | None = None
    client_id: str | None = None
    scope: str | None = None
