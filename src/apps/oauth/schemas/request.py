from __future__ import annotations

from src.core.utils.schema import CamelCaseModel


class OAuthStartRequest(CamelCaseModel):
    user_id: str


class ConnectionDeleteRequest(CamelCaseModel):
    connection_id: str
