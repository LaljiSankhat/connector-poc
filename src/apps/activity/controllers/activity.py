from __future__ import annotations

from typing import Annotated
from fastapi import APIRouter, Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.activity.schemas import ConnectionActivityResponse, ActivityStatsResponse
from src.apps.activity.services.activity_service import ActivityService
from src.core.db import db_session
from src.core.exceptions import UnauthorizedError
from src.config import settings
from src.core.utils.schema import BaseResponse

activity_router = APIRouter(prefix="/admin/activity", tags=["Admin Activity"])


async def verify_admin_secret(
    x_admin_secret: Annotated[str | None, Header(description="Admin secret key")] = None
) -> None:
    if not x_admin_secret or x_admin_secret != settings.CUSTOM_OAUTH_ADMIN_KEY:
        raise UnauthorizedError("Invalid admin secret key")


@activity_router.get(
    "/connections",
    response_model=BaseResponse[list[ConnectionActivityResponse]],
    dependencies=[Depends(verify_admin_secret)],
)
async def list_connections_activity(
    session: Annotated[AsyncSession, Depends(db_session)],
):
    service = ActivityService()
    activity_list = await service.get_connections_activity(session)
    return BaseResponse(data=activity_list)


@activity_router.get(
    "/stats",
    response_model=BaseResponse[ActivityStatsResponse],
    dependencies=[Depends(verify_admin_secret)],
)
async def get_activity_stats(
    session: Annotated[AsyncSession, Depends(db_session)],
):
    service = ActivityService()
    stats = await service.get_activity_stats(session)
    return BaseResponse(data=stats)
