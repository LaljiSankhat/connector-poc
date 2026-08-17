from __future__ import annotations

from datetime import datetime, timezone, timedelta
from typing import Sequence
from sqlalchemy import select, func, desc, delete
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.logs.models.api_log import RequestLog
from src.apps.logs.schemas import ApiLogStatsResponse


class LogService:
    async def get_logs(
        self,
        session: AsyncSession,
        page: int = 1,
        limit: int = 50,
        method: str | None = None,
        status_code: int | None = None,
        path_query: str | None = None,
        user_id: str | None = None,
        provider: str | None = None,
    ) -> tuple[Sequence[RequestLog], int]:
        stmt = select(RequestLog)

        if method:
            stmt = stmt.where(RequestLog.method == method.upper().strip())
        if status_code:
            stmt = stmt.where(RequestLog.status_code == status_code)
        if path_query:
            stmt = stmt.where(RequestLog.path.ilike(f"%{path_query.strip()}%"))
        if user_id:
            stmt = stmt.where(RequestLog.user_id == user_id.strip())
        if provider:
            stmt = stmt.where(RequestLog.provider == provider.strip().lower())

        # Total count query
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total_result = await session.execute(count_stmt)
        total = total_result.scalar_one()

        # Paginated items query
        offset = (page - 1) * limit
        stmt = stmt.order_by(desc(RequestLog.created_at)).offset(offset).limit(limit)
        result = await session.execute(stmt)
        items = result.scalars().all()

        return items, total

    async def get_stats(self, session: AsyncSession) -> ApiLogStatsResponse:
        now_utc = datetime.now(timezone.utc)
        start_of_today = now_utc.replace(hour=0, minute=0, second=0, microsecond=0).replace(tzinfo=None)

        # Total requests
        total_stmt = select(func.count(RequestLog.id))
        total_res = await session.execute(total_stmt)
        total_reqs = total_res.scalar_one() or 0

        # Error count (status >= 400)
        error_stmt = select(func.count(RequestLog.id)).where(RequestLog.status_code >= 400)
        error_res = await session.execute(error_stmt)
        error_cnt = error_res.scalar_one() or 0

        # Avg duration
        avg_stmt = select(func.avg(RequestLog.duration_ms))
        avg_res = await session.execute(avg_stmt)
        avg_dur = float(avg_res.scalar_one() or 0.0)

        # Requests today
        today_stmt = select(func.count(RequestLog.id)).where(RequestLog.created_at >= start_of_today)
        today_res = await session.execute(today_stmt)
        reqs_today = today_res.scalar_one() or 0

        # Active users today
        users_stmt = select(func.count(func.distinct(RequestLog.user_id))).where(
            RequestLog.created_at >= start_of_today,
            RequestLog.user_id.isnot(None)
        )
        users_res = await session.execute(users_stmt)
        users_today = users_res.scalar_one() or 0

        err_rate = round((error_cnt / total_reqs * 100), 2) if total_reqs > 0 else 0.0

        return ApiLogStatsResponse(
            total_requests=total_reqs,
            error_count=error_cnt,
            error_rate_percent=err_rate,
            avg_duration_ms=round(avg_dur, 2),
            requests_today=reqs_today,
            active_users_today=users_today,
        )

    async def clear_logs(self, session: AsyncSession) -> int:
        stmt = delete(RequestLog)
        result = await session.execute(stmt)
        return result.rowcount
