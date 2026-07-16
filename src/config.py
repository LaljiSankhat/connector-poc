from __future__ import annotations

from enum import StrEnum
from functools import lru_cache

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppEnvironment(StrEnum):
    LOCAL = "Local"
    DEVELOPMENT = "Development"
    PRODUCTION = "Production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "gmail-mcp-connector"
    APP_VERSION: str = "0.1.0"
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8080
    APP_DEBUG: bool = False
    ENV: AppEnvironment = AppEnvironment.LOCAL

    DATABASE_USER: str = "postgres"
    DATABASE_PASSWORD: str = "postgres"
    DATABASE_HOST: str = "localhost"
    DATABASE_PORT: str = "5432"
    DATABASE_NAME: str = "gmail_mcp"
    DATABASE_URL: str | None = None

    REDIS_URL: str = "redis://localhost:6379/0"

    ENCRYPTION_KEY: str = "dev-encryption-key-change-in-production"

    JWT_SECRET_KEY: str = "dev-jwt-secret-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXP: int = 3600
    REFRESH_TOKEN_EXP: int = 86400

    GOOGLE_CLIENT_ID: str = "placeholder-google-client-id"
    GOOGLE_CLIENT_SECRET: str = "placeholder-google-client-secret"
    GOOGLE_REDIRECT_URI: str = "http://localhost:8080/auth/google/callback"

    SENTRY_SDK_DSN: str | None = None

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def assemble_db_url(cls, val: str | None) -> str:
        if val:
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
