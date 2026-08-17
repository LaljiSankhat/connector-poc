from __future__ import annotations

from sqlalchemy import String, Text, Integer, Float
from sqlalchemy.orm import Mapped, mapped_column

from src.core.db import Base
from src.core.utils.mixins import TimeStampMixin, UUIDPrimaryKeyMixin


class RequestLog(Base, UUIDPrimaryKeyMixin, TimeStampMixin):
    __tablename__ = "api_request_logs"
    __table_args__ = {"extend_existing": True}

    method: Mapped[str] = mapped_column(String(10), nullable=False)
    path: Mapped[str] = mapped_column(String(500), index=True, nullable=False)
    status_code: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    request_body: Mapped[str | None] = mapped_column(Text, nullable=True)
    response_body: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    user_id: Mapped[str | None] = mapped_column(String(255), index=True, nullable=True)
    provider: Mapped[str | None] = mapped_column(String(50), index=True, nullable=True)
    duration_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    def __repr__(self) -> str:
        return f"<RequestLog(method={self.method}, path={self.path}, status={self.status_code}, duration={self.duration_ms}ms)>"
