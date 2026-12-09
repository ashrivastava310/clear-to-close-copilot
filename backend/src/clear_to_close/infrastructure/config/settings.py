"""Application settings loaded from environment variables and the repository's .env file.

Every variable uses the ``CTC_`` prefix. Secrets are ``SecretStr`` so they never appear in
logs or error messages. Invalid configuration stops the application at start-up.
"""

from __future__ import annotations

from enum import StrEnum
from pathlib import Path

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# settings.py → config → infrastructure → clear_to_close → src → backend → repository root
REPO_ROOT = Path(__file__).resolve().parents[5]
_MIN_API_KEY_LENGTH = 16


class Environment(StrEnum):
    """Deployment environment."""

    DEVELOPMENT = "development"
    TEST = "test"
    PRODUCTION = "production"


class LogFormat(StrEnum):
    """Log output format."""

    CONSOLE = "console"
    JSON = "json"


class LlmProvider(StrEnum):
    """Supported LLM providers (phase 5)."""

    DISABLED = "disabled"
    AZURE_OPENAI = "azure_openai"
    ANTHROPIC = "anthropic"


class Settings(BaseSettings):
    """All runtime configuration for the backend."""

    model_config = SettingsConfigDict(
        env_prefix="CTC_",
        env_file=REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
    )

    app_name: str = "Clear-to-Close Copilot"
    environment: Environment = Environment.DEVELOPMENT
    log_level: str = "INFO"
    log_format: LogFormat = LogFormat.CONSOLE

    database_url: str = f"sqlite:///{(REPO_ROOT / 'data' / 'ctc.db').as_posix()}"
    database_echo: bool = False

    api_key: SecretStr
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    upload_dir: Path = REPO_ROOT / "uploads"
    max_upload_bytes: int = Field(default=10 * 1024 * 1024, gt=0, le=50 * 1024 * 1024)

    llm_provider: LlmProvider = LlmProvider.DISABLED
    llm_api_key: SecretStr | None = None
    llm_endpoint: str | None = None
    llm_model: str | None = None

    @field_validator("log_level")
    @classmethod
    def _valid_log_level(cls, value: str) -> str:
        level = value.upper()
        if level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ValueError(f"Unknown log level: {value}")
        return level

    @field_validator("api_key")
    @classmethod
    def _strong_api_key(cls, value: SecretStr) -> SecretStr:
        secret = value.get_secret_value()
        if len(secret) < _MIN_API_KEY_LENGTH or secret.startswith("change-me"):
            raise ValueError(
                "CTC_API_KEY must be at least 16 characters and not the placeholder value. "
                'Generate one with: python -c "import secrets; print(secrets.token_urlsafe(32))"'
            )
        return value

    @model_validator(mode="after")
    def _llm_settings_complete(self) -> Settings:
        if self.llm_provider is not LlmProvider.DISABLED and self.llm_api_key is None:
            raise ValueError("CTC_LLM_API_KEY is required when CTC_LLM_PROVIDER is enabled.")
        return self

    @property
    def is_production(self) -> bool:
        """True when running in production."""
        return self.environment is Environment.PRODUCTION
