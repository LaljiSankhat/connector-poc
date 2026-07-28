from __future__ import annotations

from sqlalchemy import String, Boolean, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.core.db import Base
from src.core.utils.mixins import TimeStampMixin, UUIDPrimaryKeyMixin


class AllowedUser(Base, UUIDPrimaryKeyMixin, TimeStampMixin):
    __tablename__ = "allowed_users"
    __table_args__ = {"extend_existing": True}

    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:
        return f"<AllowedUser(email={self.email}, is_active={self.is_active})>"
