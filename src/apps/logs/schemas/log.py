from __future__ import annotations

from datetime import datetime
from uuid import UUID
from src.core.utils.schema import CamelCaseModel


class ApiLogResponse(CamelCaseModel):
    id: UUID
    method: str
    path: str
    status_code: int
    duration_ms: float
    request_body: str | None
    response_body: str | None
    error_detail: str | None
    user_id: str | None
    provider: str | None
    created_at: datetime


class ApiLogListResponse(CamelCaseModel):
    total: int
    page: int
    limit: int
    items: list[ApiLogResponse]


class ApiLogStatsResponse(CamelCaseModel):
    total_requests: int
    error_count: int
    error_rate_percent: float
    avg_duration_ms: float
    requests_today: int
    active_users_today: int
