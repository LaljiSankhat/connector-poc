from __future__ import annotations

from datetime import datetime, timezone
from typing import Sequence
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.oauth.models.oauth_connection import OAuthConnection
from src.apps.oauth.models.allowed_user import AllowedUser
from src.apps.logs.models.api_log import RequestLog
from src.apps.activity.schemas import ConnectionActivityResponse, TopEndpointItem, ActivityStatsResponse


class ActivityService:
    async def get_connections_activity(self, session: AsyncSession) -> list[ConnectionActivityResponse]:
        stmt = select(OAuthConnection).order_by(desc(OAuthConnection.last_used_at))
        result = await session.execute(stmt)
        connections = result.scalars().all()

        activity_list = []
        for conn in connections:
            # Count total requests by this user_id
            req_stmt = select(func.count(RequestLog.id)).where(RequestLog.user_id == conn.user_id)
            req_res = await session.execute(req_stmt)
            count = req_res.scalar_one() or 0

            activity_list.append(
                ConnectionActivityResponse(
                    id=conn.id,
                    user_id=conn.user_id,
                    provider=conn.provider,
                    provider_account_email=conn.provider_account_email,
                    connected_at=conn.created_at,
                    last_used_at=conn.last_used_at,
                    request_count=count,
                )
            )

        return activity_list

    async def get_activity_stats(self, session: AsyncSession) -> ActivityStatsResponse:
        now_utc = datetime.now(timezone.utc)
        start_of_today = now_utc.replace(hour=0, minute=0, second=0, microsecond=0).replace(tzinfo=None)

        # Total & Active Allowed Users
        tot_users_stmt = select(func.count(AllowedUser.id))
        tot_users_res = await session.execute(tot_users_stmt)
        tot_users = tot_users_res.scalar_one() or 0

        act_users_stmt = select(func.count(AllowedUser.id)).where(AllowedUser.is_active == True)
        act_users_res = await session.execute(act_users_stmt)
        act_users = act_users_res.scalar_one() or 0

        # OAuth Connections Stats
        tot_conn_stmt = select(func.count(OAuthConnection.id))
        tot_conn_res = await session.execute(tot_conn_stmt)
        tot_conns = tot_conn_res.scalar_one() or 0

        gmail_conn_stmt = select(func.count(OAuthConnection.id)).where(OAuthConnection.provider == "gmail")
        gmail_conn_res = await session.execute(gmail_conn_stmt)
        gmail_conns = gmail_conn_res.scalar_one() or 0

        outlook_conn_stmt = select(func.count(OAuthConnection.id)).where(OAuthConnection.provider == "outlook")
        outlook_conn_res = await session.execute(outlook_conn_stmt)
        outlook_conns = outlook_conn_res.scalar_one() or 0

        # Requests Stats
        tot_req_stmt = select(func.count(RequestLog.id))
        tot_req_res = await session.execute(tot_req_stmt)
        tot_reqs = tot_req_res.scalar_one() or 0

        today_req_stmt = select(func.count(RequestLog.id)).where(RequestLog.created_at >= start_of_today)
        today_req_res = await session.execute(today_req_stmt)
        today_reqs = today_req_res.scalar_one() or 0

        # Top Endpoints
        top_end_stmt = (
            select(RequestLog.path, func.count(RequestLog.id).label("cnt"))
            .group_by(RequestLog.path)
            .order_by(desc("cnt"))
            .limit(5)
        )
        top_end_res = await session.execute(top_end_stmt)
        top_endpoints = [
            TopEndpointItem(path=row[0], count=row[1])
            for row in top_end_res.all()
        ]

        return ActivityStatsResponse(
            total_allowed_users=tot_users,
            active_allowed_users=act_users,
            total_oauth_connections=tot_conns,
            gmail_connections=gmail_conns,
            outlook_connections=outlook_conns,
            total_requests=tot_reqs,
            requests_today=today_reqs,
            top_endpoints=top_endpoints,
        )
