from __future__ import annotations

import secrets
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # App
    APP_NAME: str = "TRUTHGUARD AI"
    APP_ENV: Literal["development", "staging", "production", "test"] = "development"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    API_PREFIX: str = "/api"

    # Security
    SECRET_KEY: str = Field(default_factory=lambda: secrets.token_urlsafe(48))
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    COOKIE_NAME: str = "truthguard_access_token"
    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: Literal["lax", "strict", "none"] = "lax"
    AUTH_ALLOW_BEARER_HEADER: bool = True

    BOOTSTRAP_ADMIN_EMAIL: str = ""
    BOOTSTRAP_ADMIN_PASSWORD: str = ""
    BOOTSTRAP_ADMIN_NAME: str = "Security Admin"

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Database
    DATABASE_URL: str = "sqlite:///./truthguard.db"

    # Storage
    UPLOAD_DIR: str = "./storage/uploads"
    REPORT_DIR: str = "./storage/reports"
    MAX_IMAGE_UPLOAD_MB: int = 10
    MAX_AUDIO_UPLOAD_MB: int = 25
    MAX_VIDEO_UPLOAD_MB: int = 80
    MAX_TEXT_LENGTH: int = 25000
    MIN_TEXT_LENGTH: int = 10
    MAX_VIDEO_FRAMES: int = 12
    VIDEO_FRAME_INTERVAL_SECONDS: float = 3.0

    # Background tasks
    TASK_RUNNER: Literal["background_tasks", "celery"] = "background_tasks"
    REDIS_URL: str = "redis://localhost:6379/0"

    # Rate limits
    RATE_LIMIT_PER_MINUTE: int = 60
    AUTH_RATE_LIMIT_PER_MINUTE: int = 20

    # Outbound HTTP / SSRF
    OUTBOUND_TIMEOUT_SECONDS: float = 12.0
    OUTBOUND_MAX_BYTES: int = 1_048_576
    OUTBOUND_MAX_REDIRECTS: int = 3

    # AI / Provider Adapters
    LLM_PROVIDER: Literal["none", "openai", "openai_compatible"] = "none"
    LLM_API_KEY: str = ""
    LLM_BASE_URL: str = "https://api.openai.com/v1"
    LLM_MODEL: str = "gpt-4o-mini"

    SEARCH_PROVIDER: Literal["none", "tavily", "serper", "google_factcheck"] = "none"
    SEARCH_API_KEY: str = ""
    GOOGLE_FACTCHECK_API_KEY: str = ""

    OCR_PROVIDER: Literal["auto", "tesseract", "none"] = "auto"
    TESSERACT_CMD: str = ""

    VISION_PROVIDER: Literal["none", "openai", "openai_compatible"] = "none"
    VISION_API_KEY: str = ""
    VISION_BASE_URL: str = "https://api.openai.com/v1"
    VISION_MODEL: str = "gpt-4o-mini"

    STT_PROVIDER: Literal["none", "openai_whisper", "faster_whisper"] = "none"
    STT_API_KEY: str = ""
    STT_BASE_URL: str = "https://api.openai.com/v1"
    STT_MODEL: str = "whisper-1"
    FASTER_WHISPER_MODEL_SIZE: str = "base"

    SYNTHETIC_MEDIA_PROVIDER: Literal["none", "http_adapter"] = "none"
    SYNTHETIC_MEDIA_ENDPOINT: str = ""
    SYNTHETIC_MEDIA_API_KEY: str = ""
    SYNTHETIC_MEDIA_NAME: str = ""
    SYNTHETIC_MEDIA_VERSION: str = ""

    REVERSE_IMAGE_PROVIDER: Literal["none", "http_adapter"] = "none"
    REVERSE_IMAGE_ENDPOINT: str = ""
    REVERSE_IMAGE_API_KEY: str = ""

    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, value: str) -> str:
        if value.startswith("CHANGE_ME"):
            return secrets.token_urlsafe(48)
        return value

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def upload_path(self) -> Path:
        path = Path(self.UPLOAD_DIR).resolve()
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def report_path(self) -> Path:
        path = Path(self.REPORT_DIR).resolve()
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
