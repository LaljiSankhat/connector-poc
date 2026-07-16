from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.apps.handlers import start_exception_handlers
from src.config import settings
from src.core.utils.schema import BaseResponse

logger = logging.getLogger("uvicorn")


def create_app() -> FastAPI:
    _app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        docs_url="/docs",
        redoc_url="/redoc",
        swagger_ui_parameters={
            "defaultModelsExpandDepth": -1,
            "displayRequestDuration": True,
            "tryItOutEnabled": True,
        },
    )

    _app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    init_routers(_app)
    root_health_path(_app)
    start_exception_handlers(_app)

    return _app


def init_routers(_app: FastAPI) -> None:
    from src.apps.oauth.controllers import oauth_router
    from src.mcp_connector.app import mcp

    base_router = APIRouter()
    base_router.include_router(oauth_router)
    _app.include_router(base_router)

    # Mount FastMCP HTTP app at /mcp
    mcp_http_app = mcp.streamable_http_app()
    _app.mount("/mcp", mcp_http_app)


def root_health_path(_app: FastAPI) -> None:
    @_app.get("/healthcheck", tags=["Health"])
    async def healthcheck() -> BaseResponse[dict]:
        return BaseResponse(data={"status": "ok"})


def get_app() -> FastAPI:
    return create_app()
