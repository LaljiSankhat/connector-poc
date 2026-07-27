from __future__ import annotations

import json
from typing import Annotated
from urllib.parse import urlencode
from uuid import UUID

from fastapi import APIRouter, Depends, Form, Query, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.apps.oauth.models.oauth_connection import OAuthConnection
from src.apps.oauth.schemas.request import ConnectionDeleteRequest
from src.apps.oauth.schemas.response import (
    OAuthCallbackResponse,
    OAuthConnectionResponse,
    OAuthStartResponse,
)
from src.apps.oauth.services.oauth_service import OAuthService
from src.apps.oauth.services.microsoft_oauth_service import MicrosoftOAuthService
from src.apps.oauth.services.custom_oauth_service import CustomOAuthService
from src.core.db import db_session

from src.core.utils.schema import BaseResponse, SuccessResponse

oauth_router = APIRouter(prefix="/auth", tags=["OAuth"])


def _connection_to_response(conn: OAuthConnection) -> OAuthConnectionResponse:
    scopes = []
    if conn.scopes_granted:
        try:
            scopes = json.loads(conn.scopes_granted)
        except Exception:
            scopes = []
    return OAuthConnectionResponse(
        id=conn.id,
        user_id=conn.user_id,
        provider=conn.provider,
        provider_account_email=conn.provider_account_email,
        scopes_granted=scopes,
        connected_at=conn.created_at,
        last_used_at=conn.last_used_at,
    )


@oauth_router.get(
    "/google/start",
    name="Start Google OAuth",
    description="Get the Google OAuth URL for a user or redirect directly to Google",
    operation_id="start_google_oauth",
)
async def start_google_oauth(
    user_id: Annotated[str | None, Query(description="The app-level user ID")] = None,
    response_type: Annotated[str | None, Query()] = None,
    client_id: Annotated[str | None, Query()] = None,
    redirect_uri: Annotated[str | None, Query()] = None,
    state: Annotated[str | None, Query()] = None,
    scope: Annotated[str | None, Query()] = None,
):
    # If this is an OAuth flow redirect from ChatGPT (response_type is present)
    if response_type == "code":
        if not settings.GOOGLE_CLIENT_ID or "placeholder" in settings.GOOGLE_CLIENT_ID:
            error_html = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><title>Configuration Error</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>body { font-family: 'Inter', sans-serif; background-color: #0b0f19; color: #f3f4f6; display: flex; align-items: center; justify-content: center; min-height: 100vh; text-align: center; margin: 0; } .card { background: rgba(255, 255, 255, 0.03); backdrop-filter: blur(16px); border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 24px; padding: 40px; max-width: 440px; } h2 { color: #ef4444; } p { color: #9ca3af; line-height: 1.6; } code { background: rgba(255, 255, 255, 0.1); padding: 2px 6px; border-radius: 4px; color: #f3f4f6; }</style></head>
<body><div class="card"><h2>Google OAuth Not Configured</h2><p>Please set a valid <code>GOOGLE_CLIENT_ID</code> and <code>GOOGLE_CLIENT_SECRET</code> in your <code>.env</code> file before authenticating with Gmail.</p></div></body></html>"""
            return HTMLResponse(content=error_html, status_code=400)

        # Build Google authorization URL with strict Google scopes only
        params = {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "redirect_uri": redirect_uri or settings.GOOGLE_REDIRECT_URI,
            "response_type": "code",
            "scope": " ".join(OAuthService.SCOPES),
            "access_type": "offline",
            "prompt": "consent",
            "state": state,  # Forward ChatGPT's state
        }
        google_url = f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"
        return RedirectResponse(url=google_url)


    # Otherwise, return JSON response for custom client requests
    service = OAuthService()
    auth_url = service.build_auth_url(user_id or "default_user")
    return BaseResponse(data=OAuthStartResponse(auth_url=auth_url))


@oauth_router.get(
    "/login-url",
    name="Get Custom OAuth Login URL",
    description="Get the Custom OAuth login URL to present to the user when login is requested or authentication is required",
    operation_id="get_login_url",
)
async def get_login_url(
    user_id: Annotated[str | None, Query(description="The app-level user ID")] = None,
) -> BaseResponse[dict]:
    uid = user_id or "default_user"
    base_url = settings.PUBLIC_URL or "http://localhost:8080"
    url = f"{base_url.rstrip('/')}/auth/custom/start?user_id={uid}"
    return BaseResponse(
        data={
            "login_url": url,
            "instructions": f"Please click this link to authenticate your email account: {url}",
        }
    )


@oauth_router.get(
    "/google/callback",
    name="Google OAuth Callback",
    description="Handle the Google OAuth callback",
    operation_id="google_oauth_callback",
)
async def google_callback(
    request: Request,
    session: Annotated[AsyncSession, Depends(db_session)],
    code: Annotated[str | None, Query()] = None,
    state: Annotated[str | None, Query()] = None,
    error: Annotated[str | None, Query()] = None,
) -> HTMLResponse:
    """
    Handles Google OAuth callback.
    On success: shows a beautiful HTML page confirming connection.
    On error: shows a polished error page.
    """
    base_html = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{title}</title>
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
        <style>
            body {{
                font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
                background-color: #0b0f19;
                color: #f3f4f6;
                margin: 0;
                display: flex;
                align-items: center;
                justify-content: center;
                min-height: 100vh;
                text-align: center;
                padding: 20px;
                box-sizing: border-box;
            }}
            .card {{
                background: rgba(255, 255, 255, 0.03);
                backdrop-filter: blur(16px);
                border: 1px solid rgba(255, 255, 255, 0.08);
                border-radius: 24px;
                padding: 40px 32px;
                max-width: 440px;
                width: 100%;
                box-shadow: 0 20px 40px rgba(0, 0, 0, 0.3);
                animation: fadeIn 0.6s cubic-bezier(0.16, 1, 0.3, 1) forwards;
            }}
            @keyframes fadeIn {{
                from {{ opacity: 0; transform: translateY(20px); }}
                to {{ opacity: 1; transform: translateY(0); }}
            }}
            .icon-container {{
                width: 80px;
                height: 80px;
                border-radius: 50%;
                display: flex;
                align-items: center;
                justify-content: center;
                margin: 0 auto 24px auto;
            }}
            .success-icon {{
                background: rgba(16, 185, 129, 0.1);
                color: #10b981;
                border: 1px solid rgba(16, 185, 129, 0.2);
            }}
            .error-icon {{
                background: rgba(239, 68, 68, 0.1);
                color: #ef4444;
                border: 1px solid rgba(239, 68, 68, 0.2);
            }}
            h2 {{
                font-size: 24px;
                font-weight: 600;
                margin: 0 0 12px 0;
            }}
            .success-title {{
                color: #10b981;
            }}
            .error-title {{
                color: #ef4444;
            }}
            p {{
                font-size: 15px;
                color: #9ca3af;
                line-height: 1.6;
                margin: 0 0 24px 0;
            }}
            strong {{
                color: #ffffff;
                font-weight: 500;
            }}
            .btn {{
                display: inline-block;
                background: #2563eb;
                color: white;
                font-weight: 600;
                font-size: 15px;
                padding: 12px 24px;
                border-radius: 12px;
                text-decoration: none;
                transition: all 0.2s ease;
                box-shadow: 0 4px 12px rgba(37, 99, 235, 0.2);
            }}
            .btn:hover {{
                background: #1d4ed8;
                transform: translateY(-1px);
                box-shadow: 0 6px 16px rgba(37, 99, 235, 0.3);
            }}
            .btn-secondary {{
                background: rgba(255, 255, 255, 0.08);
                color: #f3f4f6;
                box-shadow: none;
            }}
            .btn-secondary:hover {{
                background: rgba(255, 255, 255, 0.12);
                box-shadow: none;
            }}
        </style>
    </head>
    <body>
        <div class="card">
            <div class="icon-container {icon_class}">
                {icon_svg}
            </div>
            <h2 class="{title_class}">{headline}</h2>
            <p>{message}</p>
            {action_button}
        </div>
    </body>
    </html>
    """

    success_svg = """<svg xmlns="http://www.w3.org/2000/svg" width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>"""
    error_svg = """<svg xmlns="http://www.w3.org/2000/svg" width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>"""

    if error:
        return HTMLResponse(
            content=base_html.format(
                title="Authorization Failed",
                icon_class="error-icon",
                icon_svg=error_svg,
                title_class="error-title",
                headline="Authorization Failed",
                message=f"Google returned an error: <strong>{error}</strong>.<br>Please try connecting your account again.",
                action_button='<a href="#" onclick="window.close()" class="btn btn-secondary">Close Window</a>'
            ),
            status_code=400,
        )

    if not code or not state:
        return HTMLResponse(
            content=base_html.format(
                title="Missing Parameters",
                icon_class="error-icon",
                icon_svg=error_svg,
                title_class="error-title",
                headline="Missing Parameters",
                message="The authorization code or state was missing from Google callback.",
                action_button='<a href="#" onclick="window.close()" class="btn btn-secondary">Close Window</a>'
            ),
            status_code=400,
        )

    try:
        service = OAuthService()
        connection = await service.handle_callback(session, code, state)
        return HTMLResponse(
            content=base_html.format(
                title="Gmail Connected",
                icon_class="success-icon",
                icon_svg=success_svg,
                title_class="success-title",
                headline="Gmail Connected Successfully!",
                message=f"Your Gmail account <strong>{connection.provider_account_email}</strong> is now securely connected to the MCP Connector.",
                action_button='<a href="#" onclick="window.close()" class="btn">Return to ChatGPT</a>'
            ),
            status_code=200,
        )
    except Exception as exc:
        return HTMLResponse(
            content=base_html.format(
                title="Connection Error",
                icon_class="error-icon",
                icon_svg=error_svg,
                title_class="error-title",
                headline="Connection Error",
                message=f"An error occurred: <strong>{str(exc)}</strong>",
                action_button='<a href="#" onclick="window.close()" class="btn btn-secondary">Close Window</a>'
            ),
            status_code=500,
        )


@oauth_router.get(
    "/connections",
    status_code=status.HTTP_200_OK,
    name="List connections",
    description="List all OAuth connections for a user",
    operation_id="list_connections",
)
async def list_connections(
    user_id: Annotated[str, Query(description="The app-level user ID")],
    session: Annotated[AsyncSession, Depends(db_session)],
) -> BaseResponse[list[OAuthConnectionResponse]]:
    service = OAuthService()
    connections = await service.list_connections(session, user_id)
    data = [_connection_to_response(c) for c in connections]
    return BaseResponse(data=data)


@oauth_router.delete(
    "/connections/{connection_id}",
    status_code=status.HTTP_200_OK,
    name="Delete connection",
    description="Revoke and delete an OAuth connection",
    operation_id="delete_connection",
)
async def delete_connection(
    connection_id: UUID,
    user_id: Annotated[str, Query(description="The app-level user ID")],
    session: Annotated[AsyncSession, Depends(db_session)],
) -> BaseResponse[SuccessResponse]:
    service = OAuthService()
    deleted = await service.delete_connection(session, str(connection_id), user_id)
    if not deleted:
        return BaseResponse(
            status="error",
            code=404,
            data=SuccessResponse(message="Connection not found"),
        )
    return BaseResponse(data=SuccessResponse(message="Connection deleted successfully"))


@oauth_router.post(
    "/google/token",
    name="Google OAuth Token Proxy",
    description="Proxy token exchange and refresh requests to Google",
    include_in_schema=False,
)
async def google_token_proxy(request: Request) -> dict:
    body = await request.body()
    headers = dict(request.headers)
    
    # We should exclude the host and content-length headers when forwarding to Google
    headers.pop("host", None)
    headers.pop("content-length", None)
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://oauth2.googleapis.com/token",
            content=body,
            headers=headers,
        )
        try:
            content_json = response.json()
        except Exception:
            content_json = {"error": "Invalid JSON response from Google", "details": response.text}
            
        return JSONResponse(
            status_code=response.status_code,
            content=content_json,
        )


@oauth_router.get(
    "/microsoft/start",
    name="Start Microsoft OAuth",
    description="Get the Microsoft OAuth URL for a user or redirect directly to Microsoft",
    operation_id="start_microsoft_oauth",
)
async def start_microsoft_oauth(
    user_id: Annotated[str | None, Query(description="The app-level user ID")] = None,
    response_type: Annotated[str | None, Query()] = None,
    client_id: Annotated[str | None, Query()] = None,
    redirect_uri: Annotated[str | None, Query()] = None,
    state: Annotated[str | None, Query()] = None,
    scope: Annotated[str | None, Query()] = None,
):
    if response_type == "code":
        if not settings.MICROSOFT_CLIENT_ID or "placeholder" in settings.MICROSOFT_CLIENT_ID:
            error_html = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><title>Configuration Error</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>body { font-family: 'Inter', sans-serif; background-color: #0b0f19; color: #f3f4f6; display: flex; align-items: center; justify-content: center; min-height: 100vh; text-align: center; margin: 0; } .card { background: rgba(255, 255, 255, 0.03); backdrop-filter: blur(16px); border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 24px; padding: 40px; max-width: 440px; } h2 { color: #ef4444; } p { color: #9ca3af; line-height: 1.6; } code { background: rgba(255, 255, 255, 0.1); padding: 2px 6px; border-radius: 4px; color: #f3f4f6; }</style></head>
<body><div class="card"><h2>Microsoft Outlook OAuth Not Configured</h2><p>Please set a valid <code>MICROSOFT_CLIENT_ID</code> and <code>MICROSOFT_CLIENT_SECRET</code> in your <code>.env</code> file before authenticating with Outlook.</p></div></body></html>"""
            return HTMLResponse(content=error_html, status_code=400)

        # Build Microsoft authorization URL with strict Microsoft scopes only
        params = {
            "client_id": settings.MICROSOFT_CLIENT_ID,
            "redirect_uri": redirect_uri or settings.MICROSOFT_REDIRECT_URI,
            "response_type": "code",
            "scope": " ".join(MicrosoftOAuthService.SCOPES),
            "response_mode": "query",
            "state": state,
        }
        tenant = settings.MICROSOFT_TENANT_ID or "common"
        ms_url = f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/authorize?{urlencode(params)}"
        return RedirectResponse(url=ms_url)

    service = MicrosoftOAuthService()
    auth_url = service.build_auth_url(user_id or "default_user")
    return BaseResponse(data=OAuthStartResponse(auth_url=auth_url))


@oauth_router.get(
    "/microsoft/callback",
    name="Microsoft OAuth Callback",
    description="Handle the Microsoft OAuth callback",
    operation_id="microsoft_oauth_callback",
)
async def microsoft_callback(
    request: Request,
    session: Annotated[AsyncSession, Depends(db_session)],
    code: Annotated[str | None, Query()] = None,
    state: Annotated[str | None, Query()] = None,
    error: Annotated[str | None, Query()] = None,
) -> HTMLResponse:
    base_html = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{title}</title>
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
        <style>
            body {{ font-family: 'Inter', sans-serif; background-color: #0b0f19; color: #f3f4f6; margin: 0; display: flex; align-items: center; justify-content: center; min-height: 100vh; text-align: center; padding: 20px; }}
            .card {{ background: rgba(255, 255, 255, 0.03); backdrop-filter: blur(16px); border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 24px; padding: 40px 32px; max-width: 440px; width: 100%; box-shadow: 0 20px 40px rgba(0, 0, 0, 0.3); }}
            .icon-container {{ width: 80px; height: 80px; border-radius: 50%; display: flex; align-items: center; justify-content: center; margin: 0 auto 24px auto; }}
            .success-icon {{ background: rgba(16, 185, 129, 0.1); color: #10b981; border: 1px solid rgba(16, 185, 129, 0.2); }}
            .error-icon {{ background: rgba(239, 68, 68, 0.1); color: #ef4444; border: 1px solid rgba(239, 68, 68, 0.2); }}
            h2 {{ font-size: 24px; font-weight: 600; margin: 0 0 12px 0; }}
            .success-title {{ color: #10b981; }}
            .error-title {{ color: #ef4444; }}
            p {{ font-size: 15px; color: #9ca3af; line-height: 1.6; margin: 0 0 24px 0; }}
            strong {{ color: #ffffff; font-weight: 500; }}
            .btn {{ display: inline-block; background: #2563eb; color: white; font-weight: 600; font-size: 15px; padding: 12px 24px; border-radius: 12px; text-decoration: none; }}
        </style>
    </head>
    <body>
        <div class="card">
            <div class="icon-container {icon_class}">
                {icon_svg}
            </div>
            <h2 class="{title_class}">{headline}</h2>
            <p>{message}</p>
            {action_button}
        </div>
    </body>
    </html>
    """
    success_svg = """<svg xmlns="http://www.w3.org/2000/svg" width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>"""
    error_svg = """<svg xmlns="http://www.w3.org/2000/svg" width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>"""

    if error:
        return HTMLResponse(
            content=base_html.format(
                title="Authorization Failed", icon_class="error-icon", icon_svg=error_svg, title_class="error-title",
                headline="Authorization Failed", message=f"Microsoft returned an error: <strong>{error}</strong>.",
                action_button='<a href="#" onclick="window.close()" class="btn">Close Window</a>'
            ), status_code=400,
        )

    if not code or not state:
        return HTMLResponse(
            content=base_html.format(
                title="Missing Parameters", icon_class="error-icon", icon_svg=error_svg, title_class="error-title",
                headline="Missing Parameters", message="The authorization code or state was missing.",
                action_button='<a href="#" onclick="window.close()" class="btn">Close Window</a>'
            ), status_code=400,
        )

    try:
        service = MicrosoftOAuthService()
        connection = await service.handle_callback(session, code, state)
        return HTMLResponse(
            content=base_html.format(
                title="Outlook Connected", icon_class="success-icon", icon_svg=success_svg, title_class="success-title",
                headline="Outlook Connected Successfully!",
                message=f"Your Outlook account <strong>{connection.provider_account_email}</strong> is now securely connected.",
                action_button='<a href="#" onclick="window.close()" class="btn">Return to ChatGPT</a>'
            ), status_code=200,
        )
    except Exception as exc:
        return HTMLResponse(
            content=base_html.format(
                title="Connection Error", icon_class="error-icon", icon_svg=error_svg, title_class="error-title",
                headline="Connection Error", message=f"An error occurred: <strong>{str(exc)}</strong>",
                action_button='<a href="#" onclick="window.close()" class="btn">Close Window</a>'
            ), status_code=500,
        )


@oauth_router.post(
    "/microsoft/token",
    name="Microsoft OAuth Token Proxy",
    description="Proxy token exchange and refresh requests to Microsoft",
    include_in_schema=False,
)
async def microsoft_token_proxy(request: Request) -> dict:
    body = await request.body()
    headers = dict(request.headers)
    headers.pop("host", None)
    headers.pop("content-length", None)
    tenant = settings.MICROSOFT_TENANT_ID or "common"

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token",
            content=body,
            headers=headers,
        )
        try:
            content_json = response.json()
        except Exception:
            content_json = {"error": "Invalid JSON response from Microsoft", "details": response.text}

        return JSONResponse(
            status_code=response.status_code,
            content=content_json,
        )


# ==========================================
# Custom OAuth Gate & Provider Selection UIs
# ==========================================

@oauth_router.get(
    "/custom/start",
    name="Start Custom OAuth",
    description="Step 1: Custom OAuth gate requiring Admin Key verification",
    include_in_schema=True,
)
async def custom_oauth_start(
    user_id: Annotated[str | None, Query(description="The app-level user ID")] = None,
    response_type: Annotated[str | None, Query()] = None,
    client_id: Annotated[str | None, Query()] = None,
    redirect_uri: Annotated[str | None, Query()] = None,
    state: Annotated[str | None, Query()] = None,
    scope: Annotated[str | None, Query()] = None,
    error: Annotated[str | None, Query()] = None,
) -> HTMLResponse:
    error_banner = ""
    if error == "invalid_key":
        error_banner = """
        <div class="error-banner">
            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line></svg>
            <span>Invalid Admin Key. Please check your credentials and try again.</span>
        </div>
        """

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Admin Key Verification | MCP Connector</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
        * {{ box-sizing: border-box; }}
        body {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background-color: #0b0f19;
            background-image: radial-gradient(circle at 50% 0%, rgba(37, 99, 235, 0.15), transparent 70%);
            color: #f3f4f6;
            margin: 0;
            display: flex;
            align-items: center;
            justify-content: center;
            min-height: 100vh;
            padding: 24px;
        }}
        .card {{
            background: rgba(255, 255, 255, 0.03);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 24px;
            padding: 44px 36px;
            max-width: 440px;
            width: 100%;
            box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.5);
            animation: fadeIn 0.5s cubic-bezier(0.16, 1, 0.3, 1);
        }}
        @keyframes fadeIn {{
            from {{ opacity: 0; transform: translateY(16px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}
        .badge {{
            display: inline-flex;
            align-items: center;
            gap: 6px;
            background: rgba(37, 99, 235, 0.12);
            border: 1px solid rgba(37, 99, 235, 0.25);
            color: #60a5fa;
            font-size: 12px;
            font-weight: 600;
            padding: 6px 14px;
            border-radius: 20px;
            margin-bottom: 20px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}
        .icon-container {{
            width: 64px;
            height: 64px;
            border-radius: 18px;
            background: rgba(37, 99, 235, 0.15);
            border: 1px solid rgba(37, 99, 235, 0.3);
            color: #3b82f6;
            display: flex;
            align-items: center;
            justify-content: center;
            margin: 0 auto 20px auto;
        }}
        h2 {{ font-size: 24px; font-weight: 700; margin: 0 0 8px 0; text-align: center; color: #ffffff; }}
        p.subtitle {{ font-size: 14px; color: #9ca3af; line-height: 1.5; margin: 0 0 28px 0; text-align: center; }}
        .error-banner {{
            display: flex;
            align-items: center;
            gap: 10px;
            background: rgba(239, 68, 68, 0.12);
            border: 1px solid rgba(239, 68, 68, 0.3);
            color: #f87171;
            padding: 12px 16px;
            border-radius: 12px;
            font-size: 13px;
            margin-bottom: 24px;
            animation: shake 0.3s ease-in-out;
        }}
        @keyframes shake {{
            0%, 100% {{ transform: translateX(0); }}
            25% {{ transform: translateX(-4px); }}
            75% {{ transform: translateX(4px); }}
        }}
        .form-group {{ margin-bottom: 24px; text-align: left; }}
        label {{ display: block; font-size: 13px; font-weight: 600; color: #d1d5db; margin-bottom: 8px; }}
        .input-wrapper {{ position: relative; }}
        input[type="password"], input[type="text"] {{
            width: 100%;
            background: rgba(0, 0, 0, 0.25);
            border: 1px solid rgba(255, 255, 255, 0.12);
            border-radius: 12px;
            padding: 14px 16px;
            font-size: 15px;
            color: #ffffff;
            outline: none;
            transition: all 0.2s ease;
        }}
        input:focus {{
            border-color: #3b82f6;
            box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.2);
            background: rgba(0, 0, 0, 0.4);
        }}
        .toggle-pwd {{
            position: absolute;
            right: 14px;
            top: 50%;
            transform: translateY(-50%);
            background: none;
            border: none;
            color: #6b7280;
            cursor: pointer;
            padding: 4px;
            display: flex;
            align-items: center;
        }}
        .toggle-pwd:hover {{ color: #9ca3af; }}
        .btn {{
            width: 100%;
            background: linear-gradient(135deg, #2563eb, #1d4ed8);
            color: #ffffff;
            font-weight: 600;
            font-size: 15px;
            padding: 14px;
            border-radius: 12px;
            border: none;
            cursor: pointer;
            transition: all 0.2s ease;
            box-shadow: 0 4px 14px rgba(37, 99, 235, 0.35);
        }}
        .btn:hover {{
            background: linear-gradient(135deg, #3b82f6, #2563eb);
            transform: translateY(-1px);
            box-shadow: 0 6px 20px rgba(37, 99, 235, 0.45);
        }}
        .btn:active {{ transform: translateY(0); }}
        .footer-text {{ font-size: 12px; color: #6b7280; margin-top: 24px; text-align: center; }}
    </style>
</head>
<body>
    <div class="card">
        <div style="text-align: center;">
            <div class="badge">
                <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
                Step 1 of 2: Access Verification
            </div>
            <div class="icon-container">
                <svg xmlns="http://www.w3.org/2000/svg" width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect><path d="M7 11V7a5 5 0 0 1 10 0v4"></path></svg>
            </div>
            <h2>Verify Admin Key</h2>
            <p class="subtitle">Enter your system admin key to initiate the Custom GPT OAuth connection.</p>
        </div>

        {error_banner}

        <form action="/auth/custom/verify" method="POST">
            <input type="hidden" name="user_id" value="{user_id or ''}">
            <input type="hidden" name="original_state" value="{state or ''}">
            <input type="hidden" name="redirect_uri" value="{redirect_uri or ''}">
            <input type="hidden" name="response_type" value="{response_type or ''}">
            <input type="hidden" name="client_id" value="{client_id or ''}">
            <input type="hidden" name="scope" value="{scope or ''}">

            <div class="form-group">
                <label for="admin_key">Admin Key</label>
                <div class="input-wrapper">
                    <input type="password" id="admin_key" name="admin_key" placeholder="Enter secret admin key..." required autofocus>
                    <button type="button" class="toggle-pwd" onclick="togglePasswordVisibility()">
                        <svg id="pwd-icon" xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path><circle cx="12" cy="12" r="3"></circle></svg>
                    </button>
                </div>
            </div>

            <button type="submit" class="btn">Verify & Continue →</button>
        </form>

        <div class="footer-text">Protected by Custom GPT OAuth Security Gate</div>
    </div>

    <script>
        function togglePasswordVisibility() {{
            const input = document.getElementById('admin_key');
            if (input.type === 'password') {{
                input.type = 'text';
            }} else {{
                input.type = 'password';
            }}
        }}
    </script>
</body>
</html>"""
    return HTMLResponse(content=html_content, status_code=200)


@oauth_router.post(
    "/custom/verify",
    name="Verify Admin Key",
    description="Validates the admin key and generates a temporary session token",
    include_in_schema=False,
)
async def custom_oauth_verify(
    admin_key: Annotated[str, Form(...)],
    user_id: Annotated[str | None, Form()] = None,
    original_state: Annotated[str | None, Form()] = None,
    redirect_uri: Annotated[str | None, Form()] = None,
    response_type: Annotated[str | None, Form()] = None,
    client_id: Annotated[str | None, Form()] = None,
    scope: Annotated[str | None, Form()] = None,
):
    if not CustomOAuthService.verify_admin_key(admin_key):
        params = {
            "error": "invalid_key",
            "user_id": user_id or "",
            "state": original_state or "",
            "redirect_uri": redirect_uri or "",
            "response_type": response_type or "",
            "client_id": client_id or "",
            "scope": scope or "",
        }
        return RedirectResponse(url=f"/auth/custom/start?{urlencode(params)}", status_code=status.HTTP_303_SEE_OTHER)

    session_token = CustomOAuthService.create_session(
        user_id=user_id,
        original_state=original_state,
        redirect_uri=redirect_uri,
        response_type=response_type,
        client_id=client_id,
        scope=scope,
    )
    return RedirectResponse(url=f"/auth/custom/select?session_token={session_token}", status_code=status.HTTP_303_SEE_OTHER)


@oauth_router.get(
    "/custom/select",
    name="Select OAuth Provider",
    description="Step 2: Custom UI to choose between Gmail and Outlook OAuth",
    include_in_schema=True,
)
async def custom_oauth_select(
    session_token: Annotated[str | None, Query()] = None,
) -> HTMLResponse:
    session_data = CustomOAuthService.get_session(session_token or "") if session_token else None

    if not session_data:
        error_html = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Session Expired</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
        body { font-family: 'Inter', sans-serif; background-color: #0b0f19; color: #f3f4f6; margin: 0; display: flex; align-items: center; justify-content: center; min-height: 100vh; text-align: center; padding: 20px; }
        .card { background: rgba(255, 255, 255, 0.03); backdrop-filter: blur(20px); border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 24px; padding: 40px 32px; max-width: 440px; width: 100%; }
        .icon { width: 64px; height: 64px; border-radius: 50%; background: rgba(239, 68, 68, 0.1); color: #ef4444; border: 1px solid rgba(239, 68, 68, 0.2); display: flex; align-items: center; justify-content: center; margin: 0 auto 20px auto; }
        h2 { font-size: 22px; color: #ef4444; margin: 0 0 12px 0; }
        p { font-size: 14px; color: #9ca3af; line-height: 1.6; margin-bottom: 24px; }
        .btn { display: inline-block; background: rgba(255, 255, 255, 0.08); color: #f3f4f6; padding: 12px 24px; border-radius: 12px; text-decoration: none; font-weight: 600; }
    </style>
</head>
<body>
    <div class="card">
        <div class="icon">
            <svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line></svg>
        </div>
        <h2>Session Expired or Invalid</h2>
        <p>Your authentication session has expired or is invalid. Please restart the authorization process from your Custom GPT.</p>
        <a href="#" onclick="window.close()" class="btn">Close Window</a>
    </div>
</body>
</html>"""
        return HTMLResponse(content=error_html, status_code=400)

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Select Provider | Custom GPT OAuth</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
        * {{ box-sizing: border-box; }}
        body {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background-color: #0b0f19;
            background-image: radial-gradient(circle at 50% 0%, rgba(37, 99, 235, 0.15), transparent 70%);
            color: #f3f4f6;
            margin: 0;
            display: flex;
            align-items: center;
            justify-content: center;
            min-height: 100vh;
            padding: 24px;
        }}
        .card {{
            background: rgba(255, 255, 255, 0.03);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 24px;
            padding: 44px 36px;
            max-width: 480px;
            width: 100%;
            box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.5);
            animation: fadeIn 0.5s cubic-bezier(0.16, 1, 0.3, 1);
        }}
        @keyframes fadeIn {{
            from {{ opacity: 0; transform: translateY(16px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}
        .badge {{
            display: inline-flex;
            align-items: center;
            gap: 6px;
            background: rgba(16, 185, 129, 0.12);
            border: 1px solid rgba(16, 185, 129, 0.25);
            color: #34d399;
            font-size: 12px;
            font-weight: 600;
            padding: 6px 14px;
            border-radius: 20px;
            margin-bottom: 20px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}
        h2 {{ font-size: 24px; font-weight: 700; margin: 0 0 8px 0; text-align: center; color: #ffffff; }}
        p.subtitle {{ font-size: 14px; color: #9ca3af; line-height: 1.5; margin: 0 0 32px 0; text-align: center; }}
        .provider-grid {{ display: flex; flex-direction: column; gap: 16px; margin-bottom: 24px; }}
        .provider-card {{
            display: flex;
            align-items: center;
            gap: 16px;
            background: rgba(255, 255, 255, 0.03);
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 16px;
            padding: 20px;
            text-decoration: none;
            color: #ffffff;
            transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
            position: relative;
            overflow: hidden;
        }}
        .provider-card:hover {{
            background: rgba(255, 255, 255, 0.06);
            transform: translateY(-2px);
            box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.3);
        }}
        .provider-card.gmail:hover {{
            border-color: rgba(66, 133, 244, 0.5);
            box-shadow: 0 8px 25px rgba(66, 133, 244, 0.2);
        }}
        .provider-card.outlook:hover {{
            border-color: rgba(0, 120, 212, 0.5);
            box-shadow: 0 8px 25px rgba(0, 120, 212, 0.2);
        }}
        .provider-icon {{
            width: 52px;
            height: 52px;
            border-radius: 14px;
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
        }}
        .gmail-icon-bg {{ background: rgba(234, 67, 53, 0.12); border: 1px solid rgba(234, 67, 53, 0.25); }}
        .outlook-icon-bg {{ background: rgba(0, 120, 212, 0.12); border: 1px solid rgba(0, 120, 212, 0.25); }}
        .provider-info {{ flex-grow: 1; }}
        .provider-title {{ font-size: 16px; font-weight: 600; color: #ffffff; margin: 0 0 4px 0; display: flex; align-items: center; justify-content: space-between; }}
        .provider-desc {{ font-size: 13px; color: #9ca3af; margin: 0; line-height: 1.4; }}
        .arrow-icon {{ color: #6b7280; transition: transform 0.2s ease, color 0.2s ease; }}
        .provider-card:hover .arrow-icon {{ color: #ffffff; transform: translateX(4px); }}
        .footer-text {{ font-size: 12px; color: #6b7280; margin-top: 16px; text-align: center; }}
    </style>
</head>
<body>
    <div class="card">
        <div style="text-align: center;">
            <div class="badge">
                <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="20 6 9 17 4 12"></polyline></svg>
                Step 2 of 2: Admin Verified
            </div>
            <h2>Choose Email Provider</h2>
            <p class="subtitle">Select the email service account you would like to authorize for Custom GPT access.</p>
        </div>

        <div class="provider-grid">
            <a href="/auth/custom/connect/gmail?session_token={session_token}" class="provider-card gmail">
                <div class="provider-icon gmail-icon-bg">
                    <svg width="28" height="28" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                        <path d="M20 4H4C2.9 4 2 4.9 2 6V18C2 19.1 2.9 20 4 20H20C21.1 20 22 19.1 22 18V6C22 4.9 21.1 4 20 4Z" stroke="#EA4335" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                        <path d="M22 6L12 13L2 6" stroke="#EA4335" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                    </svg>
                </div>
                <div class="provider-info">
                    <div class="provider-title">
                        <span>Google Gmail</span>
                        <svg class="arrow-icon" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="5" y1="12" x2="19" y2="12"></line><polyline points="12 5 19 12 12 19"></polyline></svg>
                    </div>
                    <p class="provider-desc">Authorize Gmail to read, search, and send messages via Custom GPT.</p>
                </div>
            </a>

            <a href="/auth/custom/connect/outlook?session_token={session_token}" class="provider-card outlook">
                <div class="provider-icon outlook-icon-bg">
                    <svg width="28" height="28" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                        <path d="M16 12C16 14.2091 14.2091 16 12 16C9.79086 16 8 14.2091 8 12C8 9.79086 9.79086 8 12 8C14.2091 8 16 9.79086 16 12Z" stroke="#0078D4" stroke-width="2"/>
                        <rect x="2" y="4" width="20" height="16" rx="3" stroke="#0078D4" stroke-width="2"/>
                    </svg>
                </div>
                <div class="provider-info">
                    <div class="provider-title">
                        <span>Microsoft Outlook</span>
                        <svg class="arrow-icon" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="5" y1="12" x2="19" y2="12"></line><polyline points="12 5 19 12 12 19"></polyline></svg>
                    </div>
                    <p class="provider-desc">Authorize Microsoft Outlook / Office 365 account for email access.</p>
                </div>
            </a>
        </div>

        <div class="footer-text">Secure end-to-end OAuth 2.0 Integration</div>
    </div>
</body>
</html>"""
    return HTMLResponse(content=html_content, status_code=200)


@oauth_router.get(
    "/custom/connect/{provider}",
    name="Connect Provider",
    description="Redirects to chosen provider OAuth flow after session verification",
    include_in_schema=False,
)
async def custom_oauth_connect(
    provider: str,
    session_token: Annotated[str | None, Query()] = None,
):
    session_data = CustomOAuthService.get_session(session_token or "") if session_token else None

    if not session_data:
        error_html = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Session Expired</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
        body { font-family: 'Inter', sans-serif; background-color: #0b0f19; color: #f3f4f6; margin: 0; display: flex; align-items: center; justify-content: center; min-height: 100vh; text-align: center; padding: 20px; }
        .card { background: rgba(255, 255, 255, 0.03); backdrop-filter: blur(20px); border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 24px; padding: 40px 32px; max-width: 440px; width: 100%; }
        .icon { width: 64px; height: 64px; border-radius: 50%; background: rgba(239, 68, 68, 0.1); color: #ef4444; border: 1px solid rgba(239, 68, 68, 0.2); display: flex; align-items: center; justify-content: center; margin: 0 auto 20px auto; }
        h2 { font-size: 22px; color: #ef4444; margin: 0 0 12px 0; }
        p { font-size: 14px; color: #9ca3af; line-height: 1.6; margin-bottom: 24px; }
        .btn { display: inline-block; background: rgba(255, 255, 255, 0.08); color: #f3f4f6; padding: 12px 24px; border-radius: 12px; text-decoration: none; font-weight: 600; }
    </style>
</head>
<body>
    <div class="card">
        <div class="icon">
            <svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line></svg>
        </div>
        <h2>Session Expired or Invalid</h2>
        <p>Your authentication session has expired. Please restart the authorization process.</p>
        <a href="#" onclick="window.close()" class="btn">Close Window</a>
    </div>
</body>
</html>"""
        return HTMLResponse(content=error_html, status_code=400)

    # Revoke session token once used
    CustomOAuthService.revoke_session(session_token or "")

    params = {
        "response_type": session_data.get("response_type") or "code",
        "client_id": session_data.get("client_id") or "",
        "redirect_uri": session_data.get("redirect_uri") or "",
        "state": session_data.get("original_state") or "",
        "scope": session_data.get("scope") or "",
        "user_id": session_data.get("user_id") or "",
    }
    # Filter out empty parameters
    clean_params = {k: v for k, v in params.items() if v}

    provider_lower = provider.lower()
    if provider_lower == "gmail" or provider_lower == "google":
        return RedirectResponse(url=f"/auth/google/start?{urlencode(clean_params)}")
    elif provider_lower == "outlook" or provider_lower == "microsoft":
        return RedirectResponse(url=f"/auth/microsoft/start?{urlencode(clean_params)}")
    else:
        return HTMLResponse(content="<h3>Invalid provider specified</h3>", status_code=400)

