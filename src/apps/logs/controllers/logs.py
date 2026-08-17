from __future__ import annotations

from typing import Annotated
from fastapi import APIRouter, Depends, Query, Header, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.logs.schemas import ApiLogResponse, ApiLogListResponse, ApiLogStatsResponse
from src.apps.logs.services.log_service import LogService
from src.core.db import db_session
from src.core.exceptions import UnauthorizedError
from src.config import settings
from src.core.utils.schema import BaseResponse

logs_router = APIRouter(prefix="/admin/logs", tags=["Admin Logs"])


async def verify_admin_secret(
    x_admin_secret: Annotated[str | None, Header(description="Admin secret key")] = None
) -> None:
    if not x_admin_secret or x_admin_secret != settings.CUSTOM_OAUTH_ADMIN_KEY:
        raise UnauthorizedError("Invalid admin secret key")


@logs_router.get(
    "",
    response_model=BaseResponse[ApiLogListResponse],
    dependencies=[Depends(verify_admin_secret)],
)
async def list_logs(
    session: Annotated[AsyncSession, Depends(db_session)],
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(50, ge=1, le=200, description="Items per page"),
    method: str | None = Query(None, description="HTTP Method filter"),
    status_code: int | None = Query(None, description="HTTP status code filter"),
    path: str | None = Query(None, description="Path query string filter"),
    user_id: str | None = Query(None, description="User ID filter"),
    provider: str | None = Query(None, description="Provider filter (gmail/outlook)"),
):
    service = LogService()
    items, total = await service.get_logs(
        session,
        page=page,
        limit=limit,
        method=method,
        status_code=status_code,
        path_query=path,
        user_id=user_id,
        provider=provider,
    )

    response_items = [
        ApiLogResponse(
            id=item.id,
            method=item.method,
            path=item.path,
            status_code=item.status_code,
            duration_ms=item.duration_ms,
            request_body=item.request_body,
            response_body=item.response_body,
            error_detail=item.error_detail,
            user_id=item.user_id,
            provider=item.provider,
            created_at=item.created_at,
        )
        for item in items
    ]

    return BaseResponse(
        data=ApiLogListResponse(
            total=total,
            page=page,
            limit=limit,
            items=response_items,
        )
    )


@logs_router.get(
    "/stats",
    response_model=BaseResponse[ApiLogStatsResponse],
    dependencies=[Depends(verify_admin_secret)],
)
async def get_log_stats(
    session: Annotated[AsyncSession, Depends(db_session)],
):
    service = LogService()
    stats = await service.get_stats(session)
    return BaseResponse(data=stats)


@logs_router.delete(
    "",
    response_model=BaseResponse[dict],
    dependencies=[Depends(verify_admin_secret)],
)
async def clear_logs(
    session: Annotated[AsyncSession, Depends(db_session)],
):
    service = LogService()
    cleared_count = await service.clear_logs(session)
    return BaseResponse(data={"message": f"Cleared {cleared_count} log entries successfully"})
