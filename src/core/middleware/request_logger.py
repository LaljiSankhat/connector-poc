from __future__ import annotations

import time
import json
import logging
from typing import Callable
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from src.core.db import async_session
from src.apps.logs.models.api_log import RequestLog

logger = logging.getLogger("api_logger")

SKIP_PATHS = {"/docs", "/redoc", "/openapi.json", "/healthcheck", "/favicon.ico"}
SKIP_PREFIXES = ("/static", "/admin/", "/dashboard")


class RequestLoggerMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        path = request.url.path
        if path in SKIP_PATHS or path.startswith(SKIP_PREFIXES):
            return await call_next(request)

        start_time = time.perf_counter()
        
        # Read request body safely
        req_body_str = None
        try:
            body_bytes = await request.body()
            if body_bytes and len(body_bytes) < 10000:
                req_body_str = body_bytes.decode("utf-8", errors="replace")
            elif body_bytes:
                req_body_str = f"[Truncated body size: {len(body_bytes)} bytes]"
        except Exception:
            pass

        # Extract user_id / provider context
        user_id = request.query_params.get("user_id")
        provider = None
        if "/gmail" in path:
            provider = "gmail"
        elif "/outlook" in path:
            provider = "outlook"

        auth_header = request.headers.get("authorization")
        if not user_id and auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
            if token.startswith("eyJ"):
                try:
                    from jose import jwt
                    from src.config import settings
                    payload = jwt.decode(token, settings.CUSTOM_OAUTH_JWT_SECRET, algorithms=["HS256"])
                    user_id = payload.get("email")
                except Exception:
                    pass

        status_code = 500
        res_body_str = None
        error_detail = None

        try:
            response = await call_next(request)
            status_code = response.status_code
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)

            # Record log asynchronously in background task
            self._save_log_async(
                method=request.method,
                path=path,
                status_code=status_code,
                duration_ms=duration_ms,
                req_body=req_body_str,
                res_body=res_body_str,
                error_detail=error_detail,
                user_id=user_id,
                provider=provider,
            )

            return response
        except Exception as exc:
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            error_detail = str(exc)
            self._save_log_async(
                method=request.method,
                path=path,
                status_code=500,
                duration_ms=duration_ms,
                req_body=req_body_str,
                res_body=None,
                error_detail=error_detail,
                user_id=user_id,
                provider=provider,
            )
            raise exc

    def _save_log_async(
        self,
        method: str,
        path: str,
        status_code: int,
        duration_ms: float,
        req_body: str | None,
        res_body: str | None,
        error_detail: str | None,
        user_id: str | None,
        provider: str | None,
    ) -> None:
        import asyncio
        asyncio.create_task(
            self._write_to_db(
                method=method,
                path=path,
                status_code=status_code,
                duration_ms=duration_ms,
                req_body=req_body,
                res_body=res_body,
                error_detail=error_detail,
                user_id=user_id,
                provider=provider,
            )
        )

    async def _write_to_db(
        self,
        method: str,
        path: str,
        status_code: int,
        duration_ms: float,
        req_body: str | None,
        res_body: str | None,
        error_detail: str | None,
        user_id: str | None,
        provider: str | None,
    ) -> None:
        try:
            async with async_session() as session:
                log_entry = RequestLog(
                    method=method,
                    path=path,
                    status_code=status_code,
                    duration_ms=duration_ms,
                    request_body=req_body,
                    response_body=res_body,
                    error_detail=error_detail,
                    user_id=user_id,
                    provider=provider,
                )
                session.add(log_entry)
                await session.commit()
        except Exception as e:
            logger.error(f"Failed to record API log: {e}")
