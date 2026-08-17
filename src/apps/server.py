from __future__ import annotations

import logging

import contextlib
from typing import AsyncIterator
from fastapi import APIRouter, Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.apps.handlers import start_exception_handlers
from src.config import settings
from src.core.utils.schema import BaseResponse
from src.mcp_connector.app import mcp
from src.apps.oauth.controllers import oauth_router, custom_oauth_router
from src.apps.gmail import gmail_router
from src.apps.outlook import outlook_router
from src.apps.admin import admin_router
from src.apps.logs import logs_router
from src.apps.activity import activity_router
from src.core.middleware.request_logger import RequestLoggerMiddleware

logger = logging.getLogger("uvicorn")



@contextlib.asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # Initialize the FastMCP session manager
    # Calling streamable_http_app triggers lazy initialization of session_manager
    _ = mcp.streamable_http_app()
    
    # Run the session manager lifespan to initialize the task group
    async with mcp.session_manager.run():
        yield


def create_app() -> FastAPI:
    servers = []
    if settings.PUBLIC_URL:
        servers.append({"url": settings.PUBLIC_URL, "description": "Public base URL"})

    _app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        docs_url="/docs",
        redoc_url="/redoc",
        servers=servers,
        lifespan=lifespan,
        swagger_ui_parameters={
            "defaultModelsExpandDepth": -1,
            "displayRequestDuration": True,
            "tryItOutEnabled": True,
        },
    )

    _app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_origin_regex=".*",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    _app.add_middleware(RequestLoggerMiddleware)

    init_routers(_app)
    start_exception_handlers(_app)

    return _app


def init_routers(_app: FastAPI) -> None:
    base_router = APIRouter()
    base_router.include_router(oauth_router)
    base_router.include_router(custom_oauth_router)
    base_router.include_router(admin_router)
    base_router.include_router(logs_router)
    base_router.include_router(activity_router)
    base_router.include_router(gmail_router)
    base_router.include_router(outlook_router)

    
    root_health_path(base_router)
    _app.include_router(base_router)

    from fastapi.staticfiles import StaticFiles
    from pathlib import Path
    docs_path = Path(__file__).parent.parent.parent / "docs"
    if docs_path.exists():
        _app.mount("/docs-static", StaticFiles(directory=str(docs_path)), name="docs-static")

    fe_dist = Path(__file__).parent.parent.parent / "fe" / "dist"
    if fe_dist.exists():
        _app.mount("/dashboard", StaticFiles(directory=str(fe_dist), html=True), name="dashboard")

    # Mount FastMCP HTTP app at root '/' to expose '/mcp/sse' correctly
    mcp_http_app = mcp.streamable_http_app()
    _app.mount("/", mcp_http_app)



def root_health_path(router: APIRouter) -> None:
    @router.get("/healthcheck", tags=["Health"])
    async def healthcheck() -> BaseResponse[dict]:
        return BaseResponse(data={"status": "ok"})

    @router.get("/.well-known/oauth-authorization-server", include_in_schema=False)
    @router.get("/.well-known/openid-configuration", include_in_schema=False)
    @router.get("/mcp/.well-known/oauth-authorization-server", include_in_schema=False)
    @router.get("/mcp/.well-known/openid-configuration", include_in_schema=False)
    async def oauth_discovery() -> dict:
        return {
            "issuer": "https://accounts.google.com",
            "authorization_endpoint": "https://accounts.google.com/o/oauth2/v2/auth",
            "token_endpoint": "https://oauth2.googleapis.com/token",
            "userinfo_endpoint": "https://openidconnect.googleapis.com/v1/userinfo",
            "jwks_uri": "https://www.googleapis.com/oauth2/v3/certs",
            "response_types_supported": ["code"],
            "subject_types_supported": ["public"],
            "id_token_signing_alg_values_supported": ["RS256"],
            "scopes_supported": [
                "openid",
                "email",
                "profile",
                "https://www.googleapis.com/auth/gmail.readonly",
                "https://www.googleapis.com/auth/gmail.send",
                "https://www.googleapis.com/auth/gmail.modify",
                "https://www.googleapis.com/auth/gmail.labels"
            ],
            "token_endpoint_auth_methods_supported": ["client_secret_post", "client_secret_basic"]
        }


def get_app() -> FastAPI:
    return create_app()
