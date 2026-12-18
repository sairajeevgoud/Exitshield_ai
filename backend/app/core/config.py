"""Environment-backed application configuration."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SQLITE_PATH = REPO_ROOT / "data" / "exitshield.db"
PLACEHOLDER_PREFIXES = ("replace_with_", "your_", "<", "changeme", "todo")


def _normalize_sqlite_url(url: str) -> str:
    """Resolve relative ./data SQLite URLs against the repository root."""
    prefix = "sqlite:///./"
    if url.startswith(prefix):
        relative_part = url[len(prefix) :]
        resolved = (REPO_ROOT / relative_part).resolve()
        return f"sqlite:///{resolved.as_posix()}"
    return url


def _is_real_secret(secret: SecretStr) -> bool:
    value = secret.get_secret_value().strip()
    if not value:
        return False
    lowered = value.lower()
    return not any(lowered.startswith(prefix) for prefix in PLACEHOLDER_PREFIXES)


class Settings(BaseSettings):
    """Application settings loaded from environment variables or root .env."""

    model_config = SettingsConfigDict(
        env_file=str(REPO_ROOT / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "ExitShield AI"
    app_version: str = "0.8.0"
    milestone: str = "M08"
    app_env: str = Field(default="development", alias="APP_ENV")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    database_url: str = Field(
        default=f"sqlite:///{DEFAULT_SQLITE_PATH.as_posix()}",
        alias="DATABASE_URL",
    )
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default=["http://localhost:5173", "http://127.0.0.1:5173"],
        alias="CORS_ORIGINS",
    )

    # Hindsight Persistent Memory Configuration (M01)
    hindsight_api_url: str = Field(
        default="https://api.hindsight.vectorize.io",
        alias="HINDSIGHT_API_URL",
    )
    hindsight_api_key: SecretStr = Field(default=SecretStr(""), alias="HINDSIGHT_API_KEY")
    hindsight_bank_id: str = Field(
        default="exitshield-ai-demo-bank",
        alias="HINDSIGHT_BANK_ID",
    )
    hindsight_timeout_seconds: float = Field(
        default=30.0,
        alias="HINDSIGHT_TIMEOUT_SECONDS",
    )

    # Groq LLM Configuration (M03+)
    groq_api_key: SecretStr = Field(default=SecretStr(""), alias="GROQ_API_KEY")
    groq_model: str = Field(default="llama-3.3-70b-versatile", alias="GROQ_MODEL")

    @field_validator("database_url")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("DATABASE_URL must not be empty.")
        return _normalize_sqlite_url(cleaned)

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("hindsight_api_url")
    @classmethod
    def validate_hindsight_api_url(cls, value: str) -> str:
        cleaned = value.strip().rstrip("/")
        if not cleaned.startswith(("http://", "https://")):
            raise ValueError("HINDSIGHT_API_URL must start with http:// or https://.")
        return cleaned

    @field_validator("hindsight_bank_id")
    @classmethod
    def validate_hindsight_bank_id(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("HINDSIGHT_BANK_ID must not be empty.")
        return cleaned

    @field_validator("hindsight_timeout_seconds")
    @classmethod
    def validate_hindsight_timeout(cls, value: float) -> float:
        if value <= 0 or value > 300.0:
            raise ValueError("HINDSIGHT_TIMEOUT_SECONDS must be between 0 (exclusive) and 300.")
        return float(value)

    @property
    def hindsight_configured(self) -> bool:
        return bool(
            self.hindsight_api_url.strip()
            and self.hindsight_bank_id.strip()
            and _is_real_secret(self.hindsight_api_key)
        )

    @property
    def groq_configured(self) -> bool:
        return bool(self.groq_model.strip() and _is_real_secret(self.groq_api_key))

    def sensitive_values(self) -> list[str]:
        """Return non-empty configured secrets for log redaction filtering."""
        candidates = [
            self.hindsight_api_key.get_secret_value().strip(),
            self.groq_api_key.get_secret_value().strip(),
        ]
        return [item for item in candidates if len(item) >= 6]


@lru_cache
def get_settings() -> Settings:
    """Return cached default application settings."""
    return Settings()
