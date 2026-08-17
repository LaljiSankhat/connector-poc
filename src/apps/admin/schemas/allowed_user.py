from __future__ import annotations

from datetime import datetime
from uuid import UUID
from src.core.utils.schema import CamelCaseModel


class AllowedUserCreate(CamelCaseModel):
    email: str
    is_active: bool = True
    notes: str | None = None


class AllowedUserUpdate(CamelCaseModel):
    is_active: bool | None = None
    notes: str | None = None


class AllowedUserResponse(CamelCaseModel):
    id: UUID
    email: str
    is_active: bool
    notes: str | None
    created_at: datetime
    updated_at: datetime
