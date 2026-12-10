"""Local model adapter and settings (ADR-0012): fake transport, no network, no model needed."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx
import pytest
from pydantic import ValidationError

from clear_to_close.infrastructure.assistant.factory import build_assistant
from clear_to_close.infrastructure.assistant.llm_client import LlmError
from clear_to_close.infrastructure.assistant.local_llm import LocalJsonLlm
from tests.conftest import make_settings


def _client(status: int, payload: dict[str, Any], seen: list[httpx.Request]) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(status, json=payload)

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_local_llm_posts_json_chat_to_loopback_and_parses_reply() -> None:
    seen: list[httpx.Request] = []
    reply = {"message": {"role": "assistant", "content": '{"answer": "ok"}'}}
    llm = LocalJsonLlm("http://127.0.0.1:11434/", "qwen3:8b", 5, _client(200, reply, seen))

    assert llm.complete_json("system text", "user text") == {"answer": "ok"}
    assert llm.name == "local:qwen3:8b"
    request = seen[0]
    assert str(request.url) == "http://127.0.0.1:11434/api/chat"
    body = json.loads(request.content)
    assert body["model"] == "qwen3:8b"
    assert body["format"] == "json"
    assert body["stream"] is False
    assert body["think"] is False
    assert [m["role"] for m in body["messages"]] == ["system", "user"]
    assert "authorization" not in request.headers


def test_local_llm_defaults_to_qwen3_8b() -> None:
    assert LocalJsonLlm("http://localhost:11434", None, 5).name == "local:qwen3:8b"


@pytest.mark.parametrize(
    ("status", "payload"),
    [(500, {"error": "boom"}), (200, {"unexpected": True}), (200, {"message": {"content": "hi"}})],
)
def test_local_llm_failures_raise_llm_error(status: int, payload: dict[str, Any]) -> None:
    llm = LocalJsonLlm("http://127.0.0.1:11434", "m", 5, _client(status, payload, []))
    with pytest.raises(LlmError):
        llm.complete_json("s", "u")


def test_local_llm_unreachable_raises_llm_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    with pytest.raises(LlmError, match="could not be reached"):
        LocalJsonLlm("http://127.0.0.1:11434", "m", 5, client).complete_json("s", "u")


@pytest.mark.parametrize("url", ["http://10.0.0.5:11434", "https://models.example.com"])
def test_local_llm_refuses_non_loopback_servers(url: str) -> None:
    with pytest.raises(ValueError, match="loopback"):
        LocalJsonLlm(url, "m", 5)


def test_local_provider_needs_no_key_and_is_not_external(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, llm_provider="local")
    assert settings.llm_is_local
    assert not settings.llm_is_external
    assert settings.llm_local_url == "http://127.0.0.1:11434"


@pytest.mark.parametrize("url", ["http://192.168.1.20:11434", "ftp://127.0.0.1", "not a url"])
def test_settings_reject_non_loopback_local_url(tmp_path: Path, url: str) -> None:
    with pytest.raises(ValidationError, match="CTC_LLM_LOCAL_URL"):
        make_settings(tmp_path, llm_provider="local", llm_local_url=url)


def test_new_settings_default_to_todays_behaviour(tmp_path: Path) -> None:
    settings = make_settings(tmp_path)
    assert settings.llm_provider == "offline"
    assert not settings.llm_is_local
    assert settings.risk_explanation_enabled is False
    assert build_assistant(settings).engine == "offline"


def test_build_assistant_uses_local_model_with_offline_fallback(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, llm_provider="local", llm_model="qwen3:14b")
    assistant = build_assistant(settings)
    assert assistant.engine == "local:qwen3:14b"
