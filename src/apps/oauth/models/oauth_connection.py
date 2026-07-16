from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from src.core.db import Base
from src.core.types import ProviderType
from src.core.utils.mixins import TimeStampMixin, UUIDPrimaryKeyMixin


class OAuthConnection(Base, UUIDPrimaryKeyMixin, TimeStampMixin):
    __tablename__ = "oauth_connections"
    __table_args__ = {"extend_existing": True}

    user_id: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    provider: Mapped[str] = mapped_column(String(50), nullable=False, default=ProviderType.GMAIL)
    provider_account_email: Mapped[str] = mapped_column(String(255), nullable=False)
    encrypted_refresh_token: Mapped[str] = mapped_column(Text, nullable=False)
    access_token: Mapped[str | None] = mapped_column(Text, nullable=True)
    token_expiry: Mapped[datetime | None] = mapped_column(nullable=True)
    scopes_granted: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_used_at: Mapped[datetime | None] = mapped_column(nullable=True)

    def __repr__(self) -> str:
        return f"<OAuthConnection(user_id={self.user_id}, provider={self.provider}, email={self.provider_account_email})>"
