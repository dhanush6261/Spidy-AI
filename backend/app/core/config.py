"""
Spidy AI Personal Assistant — Application Configuration
Loads all settings from environment variables with sensible defaults.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration object — sourced from .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ────────────────────────────────────────────────────────────
    APP_NAME: str = "Spidy AI Personal Assistant"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: Literal["development", "staging", "production"] = "development"

    # ── Server ─────────────────────────────────────────────────────────────────
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # ── Security ───────────────────────────────────────────────────────────────
    SECRET_KEY: str = "change-me-in-production-use-openssl-rand-hex-32"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # ── CORS ───────────────────────────────────────────────────────────────────
    # Store as plain string, split at runtime (avoids pydantic-settings list parsing issues)
    CORS_ORIGINS_STR: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173"

    @property
    def CORS_ORIGINS(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS_STR.split(",") if o.strip()]

    # ── Database ───────────────────────────────────────────────────────────────
    DATABASE_URL: str = "sqlite+aiosqlite:///./spidy.db"
    # For PostgreSQL: postgresql+asyncpg://user:pass@localhost:5432/spidy

    # ── Redis (optional) ───────────────────────────────────────────────────────
    REDIS_URL: str | None = None

    # ── AI / LLM ───────────────────────────────────────────────────────────────
    OPENAI_API_KEY: str | None = None
    OPENAI_API_BASE: str = "https://api.openai.com/v1"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    DEFAULT_AI_MODEL: str = "qwen2.5-coder:7b"
    DEFAULT_OLLAMA_MODEL: str = "qwen2.5-coder:7b"
    AI_PROVIDER: Literal["openai", "ollama"] = "ollama"
    MAX_TOKENS: int = 2048
    TEMPERATURE: float = 0.7

    # ── File Storage ───────────────────────────────────────────────────────────
    UPLOADS_DIR: str = "uploads"
    MAX_UPLOAD_SIZE_MB: int = 50

    @property
    def uploads_path(self) -> Path:
        path = Path(self.UPLOADS_DIR)
        path.mkdir(parents=True, exist_ok=True)
        return path

    # ── Rate Limiting ──────────────────────────────────────────────────────────
    RATE_LIMIT_PER_MINUTE: int = 60

    # ── Email & SMS OTP (optional) ─────────────────────────────────────────────
    SMTP_HOST: str | None = None
    SMTP_PORT: int = 587
    SMTP_USER: str | None = None
    SMTP_PASSWORD: str | None = None
    FROM_EMAIL: str = "noreply@spidy.ai"
    ENCRYPTION_KEY: str | None = None
    TWILIO_ACCOUNT_SID: str | None = None
    TWILIO_AUTH_TOKEN: str | None = None
    TWILIO_FROM_NUMBER: str | None = None
    ADMIN_EMAIL: str | None = None

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        """Reject default or weak JWT secrets when running in production."""
        insecure_defaults = {
            "change-me-in-production-use-openssl-rand-hex-32",
            "your-super-secret-key-change-me-in-production",
        }
        if self.ENVIRONMENT == "production":
            key = self.SECRET_KEY.strip()
            if key in insecure_defaults or len(key) < 32:
                raise ValueError(
                    "SECRET_KEY must be at least 32 characters and not a default value in production"
                )
        return self


@lru_cache
def get_settings() -> Settings:
    """Return cached singleton settings instance."""
    return Settings()


settings = get_settings()
