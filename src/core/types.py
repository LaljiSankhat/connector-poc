from __future__ import annotations

from enum import StrEnum


class RoleType(StrEnum):
    USER = "user"
    ADMIN = "admin"
    OPTIONAL = "optional"


class ProviderType(StrEnum):
    GMAIL = "gmail"
    OUTLOOK = "outlook"
