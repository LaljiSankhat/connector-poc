from typing import Annotated
from fastapi import Depends, Header, Query
from src.apps.oauth.services.custom_gate_service import CustomGateService
from src.core.exceptions import UnauthorizedError
from src.constants import CUSTOM_AUTH_REQUIRED


async def require_custom_gate(
    custom_token: Annotated[str | None, Query()] = None,
    authorization: Annotated[str | None, Header()] = None,
    gate_service: Annotated[CustomGateService, Depends()] = None,
) -> str:
    token = None
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ")[1]
    elif custom_token:
        token = custom_token

    if not token:
        raise UnauthorizedError(CUSTOM_AUTH_REQUIRED)

    try:
        payload = await gate_service.verify_gate(token)
        return payload.get("email")
    except Exception:
        raise UnauthorizedError(CUSTOM_AUTH_REQUIRED)
