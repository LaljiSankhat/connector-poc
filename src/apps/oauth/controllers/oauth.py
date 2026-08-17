from __future__ import annotations

import json
from typing import Annotated
from urllib.parse import urlencode
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status, Header
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.apps.oauth.models.oauth_connection import OAuthConnection
from src.apps.oauth.schemas.request import ConnectionDeleteRequest
from src.apps.oauth.schemas.response import (
    ConnectedAccountInfo,
    OAuthCallbackResponse,
    OAuthConnectionResponse,
    OAuthStartResponse,
    UserInfoResponse,
)
from src.apps.oauth.services.oauth_service import OAuthService
from src.apps.oauth.services.microsoft_oauth_service import MicrosoftOAuthService
from src.core.db import db_session

from src.core.utils.schema import BaseResponse, SuccessResponse
from src.apps.oauth.dependencies import require_custom_gate
from src.apps.oauth.services.custom_gate_service import CustomGateService
from src.core.exceptions import UnauthorizedError, BadRequestError
from src.constants import CUSTOM_AUTH_REQUIRED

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
    request: Request,
    user_id: Annotated[str | None, Query(description="The app-level user ID")] = None,
    response_type: Annotated[str | None, Query()] = None,
    client_id: Annotated[str | None, Query()] = None,
    redirect_uri: Annotated[str | None, Query()] = None,
    state: Annotated[str | None, Query()] = None,
    scope: Annotated[str | None, Query()] = None,
    custom_token: Annotated[str | None, Query()] = None,
    gate_service: Annotated[CustomGateService, Depends()] = None,
):
    import logging
    logger = logging.getLogger(__name__)
    authorization = request.headers.get("authorization") if request else None
    logger.info(f"[GOOGLE_START] received: user_id={user_id}, response_type={response_type}, client_id={client_id}, redirect_uri={redirect_uri}, state={state[:50] if state else 'None'}..., custom_token={custom_token[:20] if custom_token else 'None'}...")
    # Verify Custom OAuth gate first
    token = None
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ")[1]
        logger.info("[GOOGLE_START] custom token extracted from Authorization header")
    elif custom_token:
        token = custom_token
        logger.info("[GOOGLE_START] custom token extracted from query params")

    is_verified = False
    if token:
        try:
            await gate_service.verify_gate(token)
            is_verified = True
            logger.info("[GOOGLE_START] custom token verified successfully")
        except Exception as e:
            logger.warning(f"[GOOGLE_START] custom token verification failed: {e}")
            pass

    if not is_verified:
        if response_type == "code":
            # Browser redirect flow -> Redirect user to Custom OAuth Service to login
            original_params = {
                "provider": "google",
                "response_type": response_type,
                "client_id": client_id,
                "redirect_uri": redirect_uri,
                "state": state,
                "scope": scope,
            }
            import base64
            from urllib.parse import quote_plus
            encoded_state = base64.urlsafe_b64encode(json.dumps(original_params).encode()).decode()
            
            base_url = settings.PUBLIC_URL or "http://localhost:8082"
            custom_callback = f"{base_url.rstrip('/')}/auth/custom/callback"
            
            # Use self-contained oauth_url (or settings.CUSTOM_OAUTH_URL)
            oauth_url = settings.CUSTOM_OAUTH_URL or base_url
            redirect_url = f"{oauth_url.rstrip('/')}/oauth/authorize?client_id={settings.CUSTOM_OAUTH_CLIENT_ID}&redirect_uri={quote_plus(custom_callback)}&response_type=code&state={encoded_state}"
            logger.info(f"[GOOGLE_START] Redirecting unverified user to Custom OAuth Service: {redirect_url}")
            return RedirectResponse(url=redirect_url)
        else:
            # API background call -> Raise 401 Unauthorized
            logger.warning("[GOOGLE_START] API background call with missing/invalid token. Raising 401 Unauthorized.")
            raise UnauthorizedError(CUSTOM_AUTH_REQUIRED)

    # If this is an OAuth flow redirect from ChatGPT (response_type is present)
    if response_type == "code":
        # Forward flow with custom token: redirect to Google using our callback redirect URL,
        # storing the ChatGPT details inside the state parameter.
        base_url = settings.PUBLIC_URL or "http://localhost:8082"
        my_redirect_uri = f"{base_url.rstrip('/')}/auth/google/callback"

        import base64
        state_data = {
            "chatgpt_redirect_uri": redirect_uri,
            "chatgpt_state": state,
            "custom_token": custom_token,
        }
        provider_state = base64.urlsafe_b64encode(json.dumps(state_data).encode()).decode()

        params = {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "redirect_uri": my_redirect_uri,
            "response_type": "code",
            "scope": " ".join(OAuthService.SCOPES),
            "access_type": "offline",
            "prompt": "consent",
            "state": provider_state,
        }
        google_url = f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"
        logger.info(f"[GOOGLE_START] Redirecting verified user to Google OAuth: {google_url}")
        return RedirectResponse(url=google_url)

    # Otherwise, return JSON response for custom client requests
    logger.info("[GOOGLE_START] Returning JSON response with auth URL for custom client")
    service = OAuthService()
    auth_url = service.build_auth_url(user_id or "default_user")
    return BaseResponse(data=OAuthStartResponse(auth_url=auth_url))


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
    gate_service: Annotated[CustomGateService, Depends()] = None,
) -> HTMLResponse:
    """
    Handles Google OAuth callback.
    On success: redirects back to ChatGPT if it was a Custom GPT authorization flow,
    otherwise shows a beautiful HTML page confirming connection.
    On error: redirects back to ChatGPT with error parameters or shows a polished error page.
    """
    import logging
    logger = logging.getLogger(__name__)
    logger.info(f"[GOOGLE_CALLBACK] incoming callback parameters: code={code[:20] if code else 'None'}..., state={state[:50] if state else 'None'}..., error={error}")
    # 1. Try to unpack the state parameter to see if it is a ChatGPT Custom OAuth flow
    chatgpt_redirect_uri = None
    chatgpt_state = None
    custom_token_val = None

    if state:
        try:
            import base64
            # Decrypt/decode the state parameter
            decoded_state = json.loads(base64.urlsafe_b64decode(state.encode()).decode())
            chatgpt_redirect_uri = decoded_state.get("chatgpt_redirect_uri")
            chatgpt_state = decoded_state.get("chatgpt_state")
            custom_token_val = decoded_state.get("custom_token")
            logger.info(f"[GOOGLE_CALLBACK] decoded state: chatgpt_redirect_uri={chatgpt_redirect_uri}, chatgpt_state={chatgpt_state[:50] if chatgpt_state else 'None'}..., custom_token={custom_token_val[:20] if custom_token_val else 'None'}...")
        except Exception as e:
            logger.error(f"[GOOGLE_CALLBACK] failed to decode state: {e}")
            pass

    # Handle ChatGPT callback redirect flow
    if chatgpt_redirect_uri:
        # Avoid 308 redirect from chat.openai.com to chatgpt.com
        chatgpt_redirect_uri = chatgpt_redirect_uri.replace("chat.openai.com", "chatgpt.com")
        logger.info(f"[GOOGLE_CALLBACK] ChatGPT flow detected, redirect target: {chatgpt_redirect_uri}")
        if error:
            logger.warning(f"[GOOGLE_CALLBACK] redirecting back with error={error}")
            params = {"error": "access_denied", "error_description": f"Google error: {error}", "state": chatgpt_state}
            return RedirectResponse(url=f"{chatgpt_redirect_uri}?{urlencode(params)}")
        if not code or not custom_token_val:
            logger.warning(f"[GOOGLE_CALLBACK] redirecting back with missing parameters: code={'present' if code else 'missing'}, custom_token={'present' if custom_token_val else 'missing'}")
            params = {"error": "invalid_request", "error_description": "Missing authorization code or custom token", "state": chatgpt_state}
            return RedirectResponse(url=f"{chatgpt_redirect_uri}?{urlencode(params)}")
        try:
            # Verify custom token
            payload = await gate_service.verify_gate(custom_token_val)
            email = payload.get("email")
            if not email:
                raise ValueError("Email not found in verified custom token")
            logger.info(f"[GOOGLE_CALLBACK] custom token verified for email={email}")

            service = OAuthService()
            base_url = settings.PUBLIC_URL or "http://localhost:8082"
            my_redirect_uri = f"{base_url.rstrip('/')}/auth/google/callback"
            
            # Exchange Google code using our server redirect URI and save it under email as user_id
            logger.info(f"[GOOGLE_CALLBACK] Exchanging Google code, using callback redirect_uri={my_redirect_uri}")
            await service.handle_callback(
                session,
                code,
                state,
                redirect_uri=my_redirect_uri,
                user_id=email
            )
            logger.info("[GOOGLE_CALLBACK] Google token exchange and connection storage successful")
            
            # Redirect back to ChatGPT with our custom token as the authorization code
            params = {"code": custom_token_val, "state": chatgpt_state}
            redirect_target = f"{chatgpt_redirect_uri}?{urlencode(params)}"
            logger.info(f"[GOOGLE_CALLBACK] Final Redirect target for ChatGPT: {redirect_target}")
            return RedirectResponse(url=redirect_target)
        except Exception as exc:
            logger.error(f"[GOOGLE_CALLBACK] Error during code exchange/verification: {exc}")
            params = {"error": "server_error", "error_description": str(exc), "state": chatgpt_state}
            return RedirectResponse(url=f"{chatgpt_redirect_uri}?{urlencode(params)}")

    # Otherwise, fallback to the standard success/error HTML templates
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
    "/logout",
    status_code=status.HTTP_200_OK,
    name="Logout",
    description="Revoke all OAuth connections and tokens for a user (called from ChatGPT privacy settings)",
    operation_id="logout",
)
async def logout(
    session: Annotated[AsyncSession, Depends(db_session)],
    request: Request,
    user_id: Annotated[str | None, Query(description="The app-level user ID")] = None,
    gate_service: Annotated[CustomGateService, Depends()] = None,
) -> BaseResponse[SuccessResponse]:
    target_user_id = user_id
    authorization = request.headers.get("authorization") if request else None
    if not target_user_id and authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ")[1]
        try:
            payload = await gate_service.verify_gate(token)
            target_user_id = payload.get("email")
        except Exception:
            pass

    if not target_user_id:
        raise UnauthorizedError("Missing user_id or valid Authorization token")

    service = OAuthService()
    count = await service.revoke_all_connections(session, target_user_id)
    return BaseResponse(
        data=SuccessResponse(
            message=f"Logged out successfully. {count} connection(s) revoked."
        )
    )


@oauth_router.get(
    "/me",
    status_code=status.HTTP_200_OK,
    name="Get current user info",
    description="Get email and connected Google/Outlook account details for the authenticated user",
    operation_id="get_current_user_info",
)
async def get_current_user_info(
    session: Annotated[AsyncSession, Depends(db_session)],
    request: Request,
    user_id: Annotated[str | None, Query(description="The app-level user ID")] = None,
    gate_service: Annotated[CustomGateService, Depends()] = None,
) -> BaseResponse[UserInfoResponse]:
    target_user_id = user_id
    authorization = request.headers.get("authorization") if request else None
    if not target_user_id and authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ")[1]
        try:
            payload = await gate_service.verify_gate(token)
            target_user_id = payload.get("email")
        except Exception as e:
            raise UnauthorizedError(f"Invalid authentication token: {str(e)}")

    if not target_user_id:
        raise UnauthorizedError("Missing user_id or valid Authorization token")

    service = OAuthService()
    connections = await service.list_connections(session, target_user_id)
    account_infos = [
        ConnectedAccountInfo(
            provider=c.provider,
            provider_account_email=c.provider_account_email,
            connected_at=c.created_at,
            last_used_at=c.last_used_at,
        )
        for c in connections
    ]
    return BaseResponse(
        data=UserInfoResponse(
            user_id=target_user_id,
            connected_accounts=account_infos,
        )
    )


@oauth_router.post(
    "/google/token",
    name="Google OAuth Token Proxy",
    description="Proxy token exchange and refresh requests to Google",
    include_in_schema=False,
)
async def google_token_proxy(
    request: Request,
    gate_service: Annotated[CustomGateService, Depends()] = None,
) -> JSONResponse:
    import logging
    from urllib.parse import parse_qs
    logger = logging.getLogger(__name__)
    body = await request.body()
    body_str = body.decode(errors='replace')
    logger.info(f"[GOOGLE_TOKEN_PROXY] incoming body: {body_str[:200]}")

    # Check if this is a custom OAuth token exchange request
    try:
        parsed_body = parse_qs(body_str)
        client_id = parsed_body.get("client_id", [None])[0]
        code = parsed_body.get("code", [None])[0]

        if client_id == settings.CUSTOM_OAUTH_CLIENT_ID or (code and code.startswith("eyJ")):
            if gate_service and code:
                try:
                    payload = await gate_service.verify_gate(code)
                    logger.info(f"[GOOGLE_TOKEN_PROXY] verified custom token for code exchange: {payload}")
                    return JSONResponse(
                        status_code=200,
                        content={
                            "access_token": code,
                            "token_type": "bearer",
                            "expires_in": settings.CUSTOM_OAUTH_SESSION_TTL_SECONDS,
                        },
                    )
                except Exception as ve:
                    logger.warning(f"[GOOGLE_TOKEN_PROXY] custom token verification failed: {ve}")
    except Exception as parse_err:
        logger.warning(f"[GOOGLE_TOKEN_PROXY] error parsing body for custom token check: {parse_err}")

    headers = dict(request.headers)
    headers.pop("host", None)
    headers.pop("content-length", None)

    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://oauth2.googleapis.com/token",
            content=body,
            headers=headers,
        )
        logger.info(f"[GOOGLE_TOKEN_PROXY] Google response: status={response.status_code}")
        try:
            content_json = response.json()
        except Exception:
            logger.warning(f"[GOOGLE_TOKEN_PROXY] Google returned non-JSON: {response.text}")
            content_json = {"error": "Invalid JSON response from Google", "details": response.text}

        return JSONResponse(
            status_code=response.status_code,
            content=content_json,
        )



@oauth_router.get(
    "/custom/callback",
    name="Custom OAuth Gate Callback",
    description="Handle callback from Custom OAuth Service and redirect to original Google/Microsoft start",
)
async def custom_callback(
    code: str,
    state: str,
):
    import logging
    logger = logging.getLogger(__name__)
    import base64
    try:
        original_params = json.loads(base64.urlsafe_b64decode(state.encode()).decode())
        logger.info(f"[CUSTOM_CALLBACK] decoded state: {original_params}")
    except Exception as e:
        logger.error(f"[CUSTOM_CALLBACK] failed to decode state: {e}")
        raise BadRequestError("Invalid state parameter")

    base_url = settings.PUBLIC_URL or "http://localhost:8082"
    custom_callback_uri = f"{base_url.rstrip('/')}/auth/custom/callback"

    async with httpx.AsyncClient() as client:
        token_url = f"{base_url.rstrip('/')}/oauth/token"
        data = {
            "grant_type": "authorization_code",
            "code": code,
            "client_id": settings.CUSTOM_OAUTH_CLIENT_ID,
            "client_secret": settings.CUSTOM_OAUTH_CLIENT_SECRET,
            "redirect_uri": custom_callback_uri,
        }
        r = await client.post(token_url, data=data)
        if r.status_code != 200:
            logger.error(f"[CUSTOM_CALLBACK] OAuth token exchange failed: status={r.status_code}, response={r.text}")
            raise UnauthorizedError("Failed to authenticate with Custom OAuth Service")

        token_res = r.json()
        custom_token = token_res.get("access_token")

    provider = original_params.get("provider", "google")
    target_path = f"/auth/{provider}/start"

    # Normalize legacy chat.openai.com domain to chatgpt.com
    raw_redirect_uri = original_params.get("redirect_uri", "")
    normalized_redirect_uri = raw_redirect_uri.replace("chat.openai.com", "chatgpt.com")
    logger.info(f"[CUSTOM_CALLBACK] provider={provider}, raw_redirect_uri={raw_redirect_uri}, normalized={normalized_redirect_uri}")

    # Rebuild the original query parameters and add custom_token
    params = {
        "custom_token": custom_token,
        "response_type": original_params.get("response_type"),
        "client_id": original_params.get("client_id"),
        "redirect_uri": normalized_redirect_uri,
        "state": original_params.get("state"),
        "scope": original_params.get("scope"),
        "tenant": original_params.get("tenant"),
    }

    # Filter out None values
    params = {k: v for k, v in params.items() if v is not None}

    redirect_url = f"{base_url.rstrip('/')}{target_path}?{urlencode(params)}"
    logger.info(f"[CUSTOM_CALLBACK] redirecting to: {redirect_url}")
    return RedirectResponse(url=redirect_url)


@oauth_router.get(
    "/microsoft/start",
    name="Start Microsoft OAuth",
    description="Get the Microsoft OAuth URL for a user or redirect directly to Microsoft",
    operation_id="start_microsoft_oauth",
)
async def start_microsoft_oauth(
    request: Request,
    user_id: Annotated[str | None, Query(description="The app-level user ID")] = None,
    response_type: Annotated[str | None, Query()] = None,
    client_id: Annotated[str | None, Query()] = None,
    redirect_uri: Annotated[str | None, Query()] = None,
    state: Annotated[str | None, Query()] = None,
    scope: Annotated[str | None, Query()] = None,
    custom_token: Annotated[str | None, Query()] = None,
    tenant: Annotated[str | None, Query()] = None,
    gate_service: Annotated[CustomGateService, Depends()] = None,
):
    import logging
    logger = logging.getLogger(__name__)
    authorization = request.headers.get("authorization") if request else None
    logger.info(f"[MICROSOFT_START] received: user_id={user_id}, response_type={response_type}, client_id={client_id}, redirect_uri={redirect_uri}, state={state[:50] if state else 'None'}..., custom_token={custom_token[:20] if custom_token else 'None'}...")
    # Verify Custom OAuth gate first
    token = None
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ")[1]
        logger.info("[MICROSOFT_START] custom token extracted from Authorization header")
    elif custom_token:
        token = custom_token
        logger.info("[MICROSOFT_START] custom token extracted from query params")

    is_verified = False
    if token:
        try:
            await gate_service.verify_gate(token)
            is_verified = True
            logger.info("[MICROSOFT_START] custom token verified successfully")
        except Exception as e:
            logger.warning(f"[MICROSOFT_START] custom token verification failed: {e}")
            pass

    if not is_verified:
        if response_type == "code":
            # Browser redirect flow -> Redirect user to Custom OAuth Service to login
            original_params = {
                "provider": "microsoft",
                "response_type": response_type,
                "client_id": client_id,
                "redirect_uri": redirect_uri,
                "state": state,
                "scope": scope,
            }
            import base64
            from urllib.parse import quote_plus
            encoded_state = base64.urlsafe_b64encode(json.dumps(original_params).encode()).decode()
            
            base_url = settings.PUBLIC_URL or "http://localhost:8082"
            custom_callback = f"{base_url.rstrip('/')}/auth/custom/callback"
            
            # Use self-contained oauth_url (or settings.CUSTOM_OAUTH_URL)
            oauth_url = settings.CUSTOM_OAUTH_URL or base_url
            redirect_url = f"{oauth_url.rstrip('/')}/oauth/authorize?client_id={settings.CUSTOM_OAUTH_CLIENT_ID}&redirect_uri={quote_plus(custom_callback)}&response_type=code&state={encoded_state}"
            logger.info(f"[MICROSOFT_START] Redirecting unverified user to Custom OAuth Service: {redirect_url}")
            return RedirectResponse(url=redirect_url)
        else:
            # API background call -> Raise 401 Unauthorized
            logger.warning("[MICROSOFT_START] API background call with missing/invalid token. Raising 401 Unauthorized.")
            raise UnauthorizedError(CUSTOM_AUTH_REQUIRED)

    if response_type == "code":
        # Forward flow with custom token: redirect to Microsoft using our callback redirect URL,
        # storing the ChatGPT details inside the state parameter.
        base_url = settings.PUBLIC_URL or "http://localhost:8082"
        my_redirect_uri = f"{base_url.rstrip('/')}/auth/microsoft/callback"
        
        import base64
        state_data = {
            "chatgpt_redirect_uri": redirect_uri,
            "chatgpt_state": state,
            "custom_token": custom_token,
        }
        provider_state = base64.urlsafe_b64encode(json.dumps(state_data).encode()).decode()

        params = {
            "client_id": settings.MICROSOFT_CLIENT_ID,
            "redirect_uri": my_redirect_uri,
            "response_type": "code",
            "scope": " ".join(MicrosoftOAuthService.SCOPES),
            "response_mode": "query",
            "state": provider_state,
            "prompt": "select_account",
        }
        target_tenant = tenant or settings.MICROSOFT_TENANT_ID or "common"
        ms_url = f"https://login.microsoftonline.com/{target_tenant}/oauth2/v2.0/authorize?{urlencode(params)}"
        logger.info(f"[MICROSOFT_START] Redirecting verified user to Microsoft OAuth: {ms_url}")
        return RedirectResponse(url=ms_url)

    logger.info("[MICROSOFT_START] Returning JSON response with auth URL for custom client")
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
    gate_service: Annotated[CustomGateService, Depends()] = None,
) -> HTMLResponse:
    import logging
    logger = logging.getLogger(__name__)
    logger.info(f"[MICROSOFT_CALLBACK] incoming callback parameters: code={code[:20] if code else 'None'}..., state={state[:50] if state else 'None'}..., error={error}")
    # 1. Try to unpack the state parameter to see if it is a ChatGPT Custom OAuth flow
    chatgpt_redirect_uri = None
    chatgpt_state = None
    custom_token_val = None

    if state:
        try:
            import base64
            # Decrypt/decode the state parameter
            decoded_state = json.loads(base64.urlsafe_b64decode(state.encode()).decode())
            chatgpt_redirect_uri = decoded_state.get("chatgpt_redirect_uri")
            chatgpt_state = decoded_state.get("chatgpt_state")
            custom_token_val = decoded_state.get("custom_token")
            logger.info(f"[MICROSOFT_CALLBACK] decoded state: chatgpt_redirect_uri={chatgpt_redirect_uri}, chatgpt_state={chatgpt_state[:50] if chatgpt_state else 'None'}..., custom_token={custom_token_val[:20] if custom_token_val else 'None'}...")
        except Exception as e:
            logger.error(f"[MICROSOFT_CALLBACK] failed to decode state: {e}")
            pass

    # Handle ChatGPT callback redirect flow
    if chatgpt_redirect_uri:
        # Avoid 308 redirect from chat.openai.com to chatgpt.com
        chatgpt_redirect_uri = chatgpt_redirect_uri.replace("chat.openai.com", "chatgpt.com")
        logger.info(f"[MICROSOFT_CALLBACK] ChatGPT flow detected, redirect target: {chatgpt_redirect_uri}")
        if error:
            logger.warning(f"[MICROSOFT_CALLBACK] redirecting back with error={error}")
            params = {"error": "access_denied", "error_description": f"Microsoft error: {error}", "state": chatgpt_state}
            return RedirectResponse(url=f"{chatgpt_redirect_uri}?{urlencode(params)}")
        if not code or not custom_token_val:
            logger.warning(f"[MICROSOFT_CALLBACK] redirecting back with missing parameters: code={'present' if code else 'missing'}, custom_token={'present' if custom_token_val else 'missing'}")
            params = {"error": "invalid_request", "error_description": "Missing authorization code or custom token", "state": chatgpt_state}
            return RedirectResponse(url=f"{chatgpt_redirect_uri}?{urlencode(params)}")
        try:
            # Verify custom token
            payload = await gate_service.verify_gate(custom_token_val)
            email = payload.get("email")
            if not email:
                raise ValueError("Email not found in verified custom token")
            logger.info(f"[MICROSOFT_CALLBACK] custom token verified for email={email}")

            service = MicrosoftOAuthService()
            base_url = settings.PUBLIC_URL or "http://localhost:8082"
            my_redirect_uri = f"{base_url.rstrip('/')}/auth/microsoft/callback"
            
            # Exchange Microsoft code using our server redirect URI and save it under email as user_id
            logger.info(f"[MICROSOFT_CALLBACK] Exchanging Microsoft code, using callback redirect_uri={my_redirect_uri}")
            await service.handle_callback(
                session,
                code,
                state,
                redirect_uri=my_redirect_uri,
                user_id=email
            )
            logger.info("[MICROSOFT_CALLBACK] Microsoft token exchange and connection storage successful")
            
            # Redirect back to ChatGPT with our custom token as the authorization code
            params = {"code": custom_token_val, "state": chatgpt_state}
            redirect_target = f"{chatgpt_redirect_uri}?{urlencode(params)}"
            logger.info(f"[MICROSOFT_CALLBACK] Final Redirect target for ChatGPT: {redirect_target}")
            return RedirectResponse(url=redirect_target)
        except Exception as exc:
            logger.error(f"[MICROSOFT_CALLBACK] Error during code exchange/verification: {exc}")
            params = {"error": "server_error", "error_description": str(exc), "state": chatgpt_state}
            return RedirectResponse(url=f"{chatgpt_redirect_uri}?{urlencode(params)}")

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
async def microsoft_token_proxy(
    request: Request,
    gate_service: Annotated[CustomGateService, Depends()] = None,
) -> JSONResponse:
    import logging
    from urllib.parse import parse_qs
    logger = logging.getLogger(__name__)
    body = await request.body()
    body_str = body.decode(errors='replace')
    logger.info(f"[MICROSOFT_TOKEN_PROXY] incoming body: {body_str[:200]}")

    # Check if this is a custom OAuth token exchange request
    try:
        parsed_body = parse_qs(body_str)
        client_id = parsed_body.get("client_id", [None])[0]
        code = parsed_body.get("code", [None])[0]

        if client_id == settings.CUSTOM_OAUTH_CLIENT_ID or (code and code.startswith("eyJ")):
            if gate_service and code:
                try:
                    payload = await gate_service.verify_gate(code)
                    logger.info(f"[MICROSOFT_TOKEN_PROXY] verified custom token for code exchange: {payload}")
                    return JSONResponse(
                        status_code=200,
                        content={
                            "access_token": code,
                            "token_type": "bearer",
                            "expires_in": settings.CUSTOM_OAUTH_SESSION_TTL_SECONDS,
                        },
                    )
                except Exception as ve:
                    logger.warning(f"[MICROSOFT_TOKEN_PROXY] custom token verification failed: {ve}")
    except Exception as parse_err:
        logger.warning(f"[MICROSOFT_TOKEN_PROXY] error parsing body for custom token check: {parse_err}")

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
        logger.info(f"[MICROSOFT_TOKEN_PROXY] Microsoft response: status={response.status_code}")
        try:
            content_json = response.json()
        except Exception:
            logger.warning(f"[MICROSOFT_TOKEN_PROXY] Microsoft returned non-JSON: {response.text}")
            content_json = {"error": "Invalid JSON response from Microsoft", "details": response.text}

        return JSONResponse(
            status_code=response.status_code,
            content=content_json,
        )

