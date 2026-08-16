from __future__ import annotations

import base64
import json
import logging

from typing import Annotated
from fastapi import APIRouter, Depends, Form, Query, status
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.apps.oauth.services.custom_gate_service import CustomGateService
from src.core.db import db_session
from src.core.exceptions import BadRequestError, UnauthorizedError
from src.config import settings
from src.core.ui.auth_templates import get_email_entry_page, get_provider_select_page

logger = logging.getLogger(__name__)

custom_oauth_router = APIRouter(tags=["Custom OAuth Server"])


@custom_oauth_router.get("/oauth/authorize", response_class=HTMLResponse)
async def oauth_authorize_get(
    client_id: Annotated[str, Query()],
    redirect_uri: Annotated[str, Query()],
    state: Annotated[str, Query()],
    response_type: Annotated[str, Query()],
    scope: Annotated[str | None, Query()] = None,
    error: Annotated[str | None, Query()] = None,
):
    logger.info(f"[OAUTH_AUTHORIZE_GET] incoming: client_id={client_id}, redirect_uri={redirect_uri}, state={state[:50] if state else 'None'}..., response_type={response_type}, scope={scope}, error={error}")
    if client_id != settings.CUSTOM_OAUTH_CLIENT_ID:
        logger.warning(f"[OAUTH_AUTHORIZE_GET] invalid client_id: received={client_id}, expected={settings.CUSTOM_OAUTH_CLIENT_ID}")
        return HTMLResponse("<h3>Invalid client_id</h3>", status_code=status.HTTP_400_BAD_REQUEST)

    # Normalize legacy chat.openai.com domain to chatgpt.com (OpenAI migrated domains)
    redirect_uri = redirect_uri.replace("chat.openai.com", "chatgpt.com")
    logger.info(f"[OAUTH_AUTHORIZE_GET] normalized redirect_uri={redirect_uri}")

    return get_email_entry_page(
        client_id=client_id,
        redirect_uri=redirect_uri,
        state=state,
        response_type=response_type,
        scope=scope,
        error=error,
    )


@custom_oauth_router.post("/oauth/authorize", response_class=HTMLResponse)
async def oauth_authorize_post(
    email: Annotated[str, Form()],
    client_id: Annotated[str, Form()],
    redirect_uri: Annotated[str, Form()],
    state: Annotated[str, Form()],
    response_type: Annotated[str, Form()],
    scope: Annotated[str | None, Form()] = None,
    gate_service: Annotated[CustomGateService, Depends()] = None,
):
    logger.info(f"[OAUTH_AUTHORIZE_POST] incoming: email={email}, client_id={client_id}, redirect_uri={redirect_uri}, state={state[:50] if state else 'None'}..., response_type={response_type}, scope={scope}")

    if client_id != settings.CUSTOM_OAUTH_CLIENT_ID:
        logger.warning(f"[OAUTH_AUTHORIZE_POST] invalid client_id: received={client_id}, expected={settings.CUSTOM_OAUTH_CLIENT_ID}")
        return HTMLResponse("<h3>Invalid client_id</h3>", status_code=status.HTTP_400_BAD_REQUEST)

    # Normalize legacy chat.openai.com domain to chatgpt.com (OpenAI migrated domains)
    redirect_uri = redirect_uri.replace("chat.openai.com", "chatgpt.com")

    is_allowed = await gate_service.check_email_allowed(email)
    logger.info(f"[OAUTH_AUTHORIZE_POST] email allowlist check: email={email}, is_allowed={is_allowed}")
    if not is_allowed:
        return get_email_entry_page(
            client_id=client_id,
            redirect_uri=redirect_uri,
            state=state,
            response_type=response_type,
            scope=scope,
            error="Your email is not on the allowlist. Access denied.",
        )

    # Issue a signed JWT token
    custom_token = gate_service.issue_token(email)
    logger.info(f"[OAUTH_AUTHORIZE_POST] issued custom_token={custom_token[:20]}...")

    # Decode the original state to extract the ChatGPT redirect URI and raw state
    chatgpt_redirect_uri = redirect_uri  # fallback: custom callback URL
    chatgpt_state = state  # fallback: original state
    try:
        original_params = json.loads(base64.urlsafe_b64decode((state + "==").encode()).decode())
        logger.info(f"[OAUTH_AUTHORIZE_POST] successfully decoded state: {original_params}")
        extracted_uri = original_params.get("redirect_uri")
        extracted_state = original_params.get("state")
        if extracted_uri:
            chatgpt_redirect_uri = extracted_uri
        if extracted_state:
            chatgpt_state = extracted_state
    except Exception as e:
        logger.error(f"[OAUTH_AUTHORIZE_POST] failed to decode state: {e}")
        pass
    # Normalize legacy chat.openai.com → chatgpt.com
    chatgpt_redirect_uri = chatgpt_redirect_uri.replace("chat.openai.com", "chatgpt.com")
    logger.info(f"[OAUTH_AUTHORIZE_POST] final values: chatgpt_redirect_uri={chatgpt_redirect_uri}, chatgpt_state={chatgpt_state[:50] if chatgpt_state else 'None'}...")

    return get_provider_select_page(
        email=email,
        custom_token=custom_token,
        chatgpt_state=chatgpt_state,
        redirect_uri=redirect_uri,
        chatgpt_redirect_uri=chatgpt_redirect_uri,
        client_id=client_id,
        response_type=response_type,
        scope=scope,
    )


@custom_oauth_router.post("/oauth/token", response_class=JSONResponse)
async def oauth_token_post(
    grant_type: Annotated[str, Form(...)],
    code: Annotated[str, Form(...)],
    client_id: Annotated[str, Form(...)],
    client_secret: Annotated[str, Form(...)],
    redirect_uri: Annotated[str | None, Form()] = None,
    gate_service: Annotated[CustomGateService, Depends()] = None,
):
    logger.info(f"[OAUTH_TOKEN_POST] incoming: grant_type={grant_type}, code={code[:20]}..., client_id={client_id}, redirect_uri={redirect_uri}")
    if grant_type != "authorization_code":
        logger.warning(f"[OAUTH_TOKEN_POST] unsupported grant_type: {grant_type}")
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"error": "unsupported_grant_type", "error_description": "Only authorization_code grant type is supported."}
        )

    if client_id != settings.CUSTOM_OAUTH_CLIENT_ID or client_secret != settings.CUSTOM_OAUTH_CLIENT_SECRET:
        logger.warning(f"[OAUTH_TOKEN_POST] invalid client authentication: client_id={client_id}")
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"error": "invalid_client", "error_description": "Invalid client_id or client_secret."}
        )

    try:
        # Verify the signed code (it is a valid JWT)
        payload = await gate_service.verify_gate(code)
        logger.info(f"[OAUTH_TOKEN_POST] code validation successful: payload={payload}")
        # Return access token (re-using the JWT token)
        return {
            "access_token": code,
            "token_type": "bearer",
            "expires_in": settings.CUSTOM_OAUTH_SESSION_TTL_SECONDS,
        }
    except Exception as e:
        logger.error(f"[OAUTH_TOKEN_POST] code validation failed: {e}")
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"error": "invalid_grant", "error_description": f"Code validation failed: {str(e)}"}
        )
