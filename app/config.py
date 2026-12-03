from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # GitHub App credentials
    github_webhook_secret: str | None = Field(
        default=None,
        description="Webhook secret configured in the GitHub App settings.",
    )
    github_marketplace_webhook_secret: str | None = Field(
        default=None,
        description=(
            "Optional dedicated webhook secret for GitHub Marketplace events. "
            "Falls back to GITHUB_WEBHOOK_SECRET if unset."
        ),
    )
    github_app_id: str | None = Field(
        default=None,
        description="Unique numeric identifier of the GitHub App.",
    )
    github_private_key: str | None = Field(
        default=None,
        description="PEM-formatted private key string for the GitHub App.",
    )
    github_private_key_path: str = Field(
        default="private-key.pem",
        description="Fallback filesystem path to the GitHub App .pem private key.",
    )

    # Metrics & Dashboard API authentication (fail-closed if unset)
    metrics_api_key: str | None = Field(
        default=None,
        description=(
            "API key required to access /metrics and /dashboard. Endpoints fail closed when unset."
        ),
    )

    # Persistence
    db_path: str = Field(
        default="metrics.db",
        description="Path to the SQLite database file.",
    )

    # Runtime & security limits
    max_payload_bytes: int = Field(
        default=2 * 1024 * 1024,
        ge=1024,
        description="Maximum allowed webhook request body size in bytes (default: 2 MiB).",
    )
    github_api_timeout_seconds: int = Field(
        default=15,
        ge=1,
        le=60,
        description="Timeout in seconds for outbound GitHub API requests.",
    )
    environment: Literal["development", "staging", "production"] = Field(
        default="production",
        description="Runtime environment name.",
    )
    log_level: str = Field(
        default="INFO",
        description="Root logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL).",
    )
    log_format: Literal["json", "text"] = Field(
        default="json",
        description="Structured JSON logging for production or human-readable text.",
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
