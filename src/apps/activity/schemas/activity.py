from __future__ import annotations

from datetime import datetime
from uuid import UUID
from src.core.utils.schema import CamelCaseModel


class ConnectionActivityResponse(CamelCaseModel):
    id: UUID
    user_id: str
    provider: str
    provider_account_email: str
    connected_at: datetime
    last_used_at: datetime | None
    request_count: int


class TopEndpointItem(CamelCaseModel):
    path: str
    count: int


class ActivityStatsResponse(CamelCaseModel):
    total_allowed_users: int
    active_allowed_users: int
    total_oauth_connections: int
    gmail_connections: int
    outlook_connections: int
    total_requests: int
    requests_today: int
    top_endpoints: list[TopEndpointItem]
