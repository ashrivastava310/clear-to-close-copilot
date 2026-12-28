"""Application settings loaded from environment variables and the repository's .env file.

Every variable uses the ``CTC_`` prefix. Secrets are ``SecretStr`` so they never appear in
logs or error messages. Invalid configuration stops the application at start-up.
"""

from __future__ import annotations

import re
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from urllib.parse import quote_plus, urlsplit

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


class DatabaseBackend(StrEnum):
    """Which database server the application uses (ADR-0009)."""

    SQLITE = "sqlite"
    SQLSERVER = "sqlserver"


_SAFE_DB_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,63}$")
_ODBC_FORBIDDEN = re.compile(r"[;{}=]")


class LogFormat(StrEnum):
    """Log output format."""

    CONSOLE = "console"
    JSON = "json"


class LlmProvider(StrEnum):
    """Engine behind the AI features (ADR-0010).

    ``offline`` uses built-in rules: no network, no key, always available. ``disabled`` is the
    old name for the same thing and is kept so existing .env files still work. ``local`` is an
    open-weights model served on this machine by Ollama (ADR-0012): no key, nothing leaves it.
    """

    OFFLINE = "offline"
    DISABLED = "disabled"
    AZURE_OPENAI = "azure_openai"
    ANTHROPIC = "anthropic"
    LOCAL = "local"


_NOT_EXTERNAL = frozenset({LlmProvider.OFFLINE, LlmProvider.DISABLED, LlmProvider.LOCAL})
LOOPBACK_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})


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

    # Database (ADR-0009). Windows authentication only: no database password is ever stored.
    database_backend: DatabaseBackend = DatabaseBackend.SQLITE
    database_url: str | None = None  # full SQLAlchemy URL; overrides everything below (tests)
    sqlite_path: Path = REPO_ROOT / "data" / "ctc.db"
    sqlserver_host: str = r"(localdb)\MSSQLLocalDB"
    sqlserver_database: str = "ClearToCloseCopilot"
    sqlserver_driver: str = "ODBC Driver 18 for SQL Server"
    # LocalDB uses a self-signed certificate. Trust it for local development only.
    sqlserver_trust_server_certificate: bool = True
    database_echo: bool = False

    api_key: SecretStr
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    # Clock. Empty (the default) uses the real time: refresh the synthetic data with
    # scripts\demo-reset.cmd so the open orders are built around today. Set a moment
    # (e.g. 2026-12-11T08:00:00Z) to freeze the app at the snapshot the data was generated for.
    demo_as_of: datetime | None = None
    model_dir: Path = REPO_ROOT / "models" / "artifacts"

    upload_dir: Path = REPO_ROOT / "uploads"
    max_upload_bytes: int = Field(default=10 * 1024 * 1024, gt=0, le=50 * 1024 * 1024)

    llm_provider: LlmProvider = LlmProvider.OFFLINE
    llm_api_key: SecretStr | None = None
    # Azure OpenAI resource URL, e.g. https://my-resource.openai.azure.com (HTTPS only).
    llm_endpoint: str | None = None
    # Anthropic model id, or the Azure OpenAI deployment name.
    llm_model: str | None = None
    llm_timeout_seconds: float = Field(default=30.0, gt=0, le=120)
    # The title reader gets its own, shorter limit: the page gives up on an upload after
    # 90 seconds, so a slow model hands over to the built-in reader well before that.
    llm_title_timeout_seconds: float = Field(default=45.0, gt=0, le=80)
    # Local model server (ADR-0012). Must be on this machine: loopback addresses only.
    llm_local_url: str = "http://127.0.0.1:11434"

    # Plain-English "why is this order at risk" on the order page (ADR-0012). Off by default.
    risk_explanation_enabled: bool = False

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

    @field_validator("sqlserver_database")
    @classmethod
    def _safe_database_name(cls, value: str) -> str:
        if not _SAFE_DB_NAME.match(value):
            raise ValueError(
                "CTC_SQLSERVER_DATABASE must be letters, digits or _ and start with a letter."
            )
        return value

    @field_validator("sqlserver_host", "sqlserver_driver")
    @classmethod
    def _no_odbc_injection(cls, value: str) -> str:
        if _ODBC_FORBIDDEN.search(value):
            raise ValueError("SQL Server host and driver may not contain ; { } or =.")
        return value

    def sqlserver_odbc(self, database: str | None = None) -> str:
        """ODBC connection string for SQL Server using Windows authentication."""
        trust = "yes" if self.sqlserver_trust_server_certificate else "no"
        return (
            f"DRIVER={{{self.sqlserver_driver}}};SERVER={self.sqlserver_host};"
            f"DATABASE={database or self.sqlserver_database};Trusted_Connection=yes;"
            f"Encrypt=yes;TrustServerCertificate={trust};APP=Clear-to-Close Copilot"
        )

    @property
    def sqlalchemy_url(self) -> str:
        """The SQLAlchemy URL for the configured database."""
        if self.database_url:
            return self.database_url
        if self.database_backend is DatabaseBackend.SQLSERVER:
            return "mssql+pyodbc:///?odbc_connect=" + quote_plus(self.sqlserver_odbc())
        return f"sqlite:///{self.sqlite_path.as_posix()}"

    @property
    def sqlserver_master_url(self) -> str:
        """URL of the server's master database, used only to create our own database."""
        return "mssql+pyodbc:///?odbc_connect=" + quote_plus(self.sqlserver_odbc("master"))

    @property
    def llm_is_external(self) -> bool:
        """True when the AI features call an external LLM provider."""
        return self.llm_provider not in _NOT_EXTERNAL

    @property
    def llm_is_local(self) -> bool:
        """True when the AI features use a model served on this machine."""
        return self.llm_provider is LlmProvider.LOCAL

    @field_validator("llm_local_url")
    @classmethod
    def _loopback_only(cls, value: str) -> str:
        url = urlsplit(value)
        if url.scheme not in {"http", "https"} or url.hostname not in LOOPBACK_HOSTS:
            raise ValueError(
                "CTC_LLM_LOCAL_URL must point at this machine, e.g. http://127.0.0.1:11434."
            )
        return value.rstrip("/")

    @model_validator(mode="after")
    def _llm_settings_complete(self) -> Settings:
        if not self.llm_is_external:
            return self
        if self.llm_api_key is None or not self.llm_api_key.get_secret_value().strip():
            raise ValueError("CTC_LLM_API_KEY is required when CTC_LLM_PROVIDER is not offline.")
        if self.llm_provider is LlmProvider.AZURE_OPENAI:
            if not self.llm_endpoint or not self.llm_endpoint.startswith("https://"):
                raise ValueError("CTC_LLM_ENDPOINT must be the https:// URL of the Azure resource.")
            if not self.llm_model:
                raise ValueError("CTC_LLM_MODEL must name the Azure OpenAI deployment.")
        return self

    @property
    def is_production(self) -> bool:
        """True when running in production."""
        return self.environment is Environment.PRODUCTION
