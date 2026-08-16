from __future__ import annotations

import os
from enum import StrEnum
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Load .env file with override=True so project settings take precedence over system environment variables
project_root = Path(__file__).parent.parent.resolve()
env_path = project_root / ".env"
if env_path.exists():
    load_dotenv(dotenv_path=env_path, override=True)
else:
    load_dotenv(override=False)


class AppEnvironment(StrEnum):
    LOCAL = "Local"
    DEVELOPMENT = "Development"
    PRODUCTION = "Production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "custom-gpt"
    APP_VERSION: str = "0.1.0"
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8080
    APP_DEBUG: bool = False
    ENV: AppEnvironment = AppEnvironment.LOCAL

    DATABASE_USER: str = "postgres"
    DATABASE_PASSWORD: str = "postgres"
    DATABASE_HOST: str = "localhost"
    DATABASE_PORT: str = "5432"
    DATABASE_NAME: str = "custom_gpt"
    DATABASE_URL: str | None = None
    PUBLIC_URL: str | None = None

    ENCRYPTION_KEY: str = "YSKkC9krT1_nc4z3-Didpxb5NRZoDnRnFyUXQCKjo7o="


    GOOGLE_CLIENT_ID: str = "placeholder-google-client-id"
    GOOGLE_CLIENT_SECRET: str = "placeholder-google-client-secret"
    GOOGLE_REDIRECT_URI: str = "http://localhost:8080/auth/google/callback"

    MICROSOFT_CLIENT_ID: str = "placeholder-microsoft-client-id"
    MICROSOFT_CLIENT_SECRET: str = "placeholder-microsoft-client-secret"
    MICROSOFT_TENANT_ID: str = "common"
    MICROSOFT_REDIRECT_URI: str = "http://localhost:8080/auth/microsoft/callback"

    CUSTOM_OAUTH_CLIENT_ID: str = "my-app-client-id"
    CUSTOM_OAUTH_CLIENT_SECRET: str = "my-app-client-secret-change-me"
    CUSTOM_OAUTH_JWT_SECRET: str = "super-secret-jwt-key"
    CUSTOM_OAUTH_ADMIN_KEY: str = "admin123"
    CUSTOM_OAUTH_SESSION_TTL_SECONDS: int = 28800
    CUSTOM_OAUTH_URL: str | None = None
    CUSTOM_OAUTH_ALLOWED_USERS_TABLE_ENABLED: bool = True
    APP_TIMEZONE: str = "Asia/Kolkata"


    SENTRY_SDK_DSN: str | None = None

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def assemble_db_url(cls, val: str | None) -> str:
        if val:
            if val.startswith("postgresql://"):
                val = val.replace("postgresql://", "postgresql+asyncpg://", 1)
            return val
        # Will be assembled from individual fields after all fields are validated
        return ""

    @model_validator(mode="after")
    def validate_required(self) -> Settings:
        if self.ENV != AppEnvironment.LOCAL and not self.DATABASE_URL:
            raise ValueError("DATABASE_URL is required in non-Local environments")
        return self

    @model_validator(mode="after")
    def assemble_db_url_if_empty(self) -> Settings:
        if not self.DATABASE_URL:
            self.DATABASE_URL = (
                f"postgresql+asyncpg://{self.DATABASE_USER}:{self.DATABASE_PASSWORD}"
                f"@{self.DATABASE_HOST}:{self.DATABASE_PORT}/{self.DATABASE_NAME}"
            )
        return self

    @property
    def is_production(self) -> bool:
        return self.ENV == AppEnvironment.PRODUCTION

    @property
    def is_development(self) -> bool:
        return self.ENV == AppEnvironment.DEVELOPMENT

    @property
    def is_local(self) -> bool:
        return self.ENV == AppEnvironment.LOCAL


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
