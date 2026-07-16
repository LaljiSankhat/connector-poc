from __future__ import annotations

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class CamelCaseModel(BaseModel):
    model_config = ConfigDict(
        alias_generator="to_camel",
        populate_by_name=True,
        arbitrary_types_allowed=True,
        from_attributes=True,
    )


class BaseResponse(CamelCaseModel, Generic[T]):
    status: str = "SUCCESS"
    code: int = 200
    data: T | None = None


class SuccessResponse(CamelCaseModel):
    message: str = "SUCCESS"
