from __future__ import annotations

from typing import Annotated
from fastapi import Depends, Header

from src.apps.oauth.services.custom_gate_service import CustomGateService
from src.core.exceptions import UnauthorizedError
from src.constants import CUSTOM_AUTH_REQUIRED


async def require_custom_gate(
    authorization: Annotated[str | None, Header()] = None,
    gate_service: Annotated[CustomGateService, Depends()] = None,
) -> str:
    """
    FastAPI dependency. Requires a valid CustomOAuth access token
    in the Authorization: Bearer header before other OAuth flows proceed.
    Raises UnauthorizedError/ForbiddenError if absent or invalid.
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise UnauthorizedError(CUSTOM_AUTH_REQUIRED)
    
    token = authorization.split(" ")[1]
    email = await gate_service.verify_gate(token)
    return email
