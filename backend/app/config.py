"""Application configuration loaded strictly from environment variables."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "AI Powered Supermarket Intelligence Assistant"
    APP_ENV: str = "development"
    DEBUG: bool = False

    # Default local SQLite ONLY when no DATABASE_URL is explicitly supplied;
    # set DATABASE_URL=mysql+pymysql://... in .env for MySQL local or production.
    DATABASE_URL: str = f"sqlite:///{(ROOT_DIR / 'supermarket_local.db').as_posix()}"
    DATABASE_SSL_CA: str = ""

    # Security: In production, JWT_SECRET_KEY MUST be explicitly provided via env.
    JWT_SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 720

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # LLM settings
    LLM_PROVIDER: str = "demo"  # groq | openai | anthropic | demo
    LLM_API_KEY: str = ""
    LLM_MODEL: str = "llama-3.3-70b-versatile"
    LLM_BASE_URL: str = ""
    LLM_TEMPERATURE: float = 0.1

    # Business rules
    EXPIRY_WARNING_DAYS: int = 14
    DEFAULT_REORDER_LEVEL: int = 15
    RATE_LIMIT_CHAT: str = "30/minute"
    RATE_LIMIT_AUTH: str = "20/minute"
    MAX_UPLOAD_SIZE_BYTES: int = 5 * 1024 * 1024

    DEFAULT_ADMIN_EMAIL: str = "admin@freshmart.app"
    DEFAULT_ADMIN_PASSWORD: str = ""

    @property
    def cors_origin_list(self) -> List[str]:
        origins = [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]
        return origins

    @property
    def resolved_jwt_secret(self) -> str:
        if self.JWT_SECRET_KEY and "CHANGE_ME" not in self.JWT_SECRET_KEY:
            return self.JWT_SECRET_KEY
        if self.APP_ENV == "production":
            raise RuntimeError(
                "JWT_SECRET_KEY environment variable must be configured in production."
            )
        # Ephemeral dev-only secret persisted in memory per process if not configured in .env
        return os.environ.setdefault(
            "_DEV_JWT_FALLBACK_SECRET",
            "dev-only-supermarket-jwt-secret-change-in-production-9f2a1d8c",
        )

    @property
    def resolved_llm_api_key(self) -> str:
        if self.LLM_API_KEY:
            return self.LLM_API_KEY
        provider = self.LLM_PROVIDER.lower()
        if provider == "groq":
            return os.environ.get("GROQ_API_KEY", "")
        if provider == "openai":
            return os.environ.get("OPENAI_API_KEY", "")
        if provider == "anthropic":
            return os.environ.get("ANTHROPIC_API_KEY", "") or os.environ.get("ANTHROPIC_AUTH_TOKEN", "")
        return ""


@lru_cache()
def get_settings() -> Settings:
    return Settings()
