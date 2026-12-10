"""Settings validation."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from tests.conftest import make_settings


def test_settings_valid_values_load(tmp_path: Path) -> None:
    settings = make_settings(tmp_path)
    assert settings.api_key.get_secret_value() not in repr(settings)


@pytest.mark.parametrize("bad_key", ["short", "change-me-to-a-long-random-value"])
def test_settings_weak_api_key_rejected(tmp_path: Path, bad_key: str) -> None:
    with pytest.raises(ValidationError, match="CTC_API_KEY"):
        make_settings(tmp_path, api_key=bad_key)


def test_settings_unknown_log_level_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValidationError):
        make_settings(tmp_path, log_level="LOUD")


def test_settings_llm_enabled_without_key_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValidationError, match="CTC_LLM_API_KEY"):
        make_settings(tmp_path, llm_provider="anthropic")


def test_sqlite_backend_builds_file_url(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, database_url=None, sqlite_path=tmp_path / "x.db")
    assert settings.sqlalchemy_url == f"sqlite:///{(tmp_path / 'x.db').as_posix()}"


def test_sqlserver_backend_uses_windows_auth_and_no_password(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, database_url=None, database_backend="sqlserver")
    odbc = settings.sqlserver_odbc()
    assert "Trusted_Connection=yes" in odbc
    assert "SERVER=(localdb)\\MSSQLLocalDB" in odbc
    assert "DATABASE=ClearToCloseCopilot" in odbc
    assert "PWD" not in odbc.upper()
    assert settings.sqlalchemy_url.startswith("mssql+pyodbc:///?odbc_connect=")
    assert "DATABASE%3Dmaster" in settings.sqlserver_master_url


@pytest.mark.parametrize("bad", ["x;DROP", "1abc", "name with space", "a]b"])
def test_sqlserver_database_name_is_validated(tmp_path: Path, bad: str) -> None:
    with pytest.raises(ValidationError):
        make_settings(tmp_path, sqlserver_database=bad)


def test_sqlserver_host_rejects_connection_string_injection(tmp_path: Path) -> None:
    with pytest.raises(ValidationError):
        make_settings(tmp_path, sqlserver_host="(localdb)\\x;DATABASE=master")


def test_llm_defaults_to_offline_engine(tmp_path: Path) -> None:
    settings = make_settings(tmp_path)
    assert settings.llm_provider.value == "offline"
    assert not settings.llm_is_external


def test_azure_openai_requires_https_endpoint_and_deployment(tmp_path: Path) -> None:
    with pytest.raises(ValidationError, match="CTC_LLM_ENDPOINT"):
        make_settings(
            tmp_path, llm_provider="azure_openai", llm_api_key="k" * 20, llm_endpoint="http://x"
        )
    with pytest.raises(ValidationError, match="CTC_LLM_MODEL"):
        make_settings(
            tmp_path,
            llm_provider="azure_openai",
            llm_api_key="k" * 20,
            llm_endpoint="https://example.openai.azure.com",
        )


def test_llm_key_is_secret(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, llm_provider="anthropic", llm_api_key="sk-secret-value-123")
    assert "sk-secret-value-123" not in repr(settings)
