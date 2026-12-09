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
