"""LLM engines and clients with fake transports: no network, no key."""

from __future__ import annotations

import json
import logging
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx
import pytest

from clear_to_close.application.dto import Briefing, DraftRequest
from clear_to_close.domain.enums import DelayCause, TitleItemType
from clear_to_close.infrastructure.assistant.factory import build_assistant
from clear_to_close.infrastructure.assistant.llm_client import (
    ANTHROPIC_URL,
    AnthropicJsonLlm,
    AzureOpenAiJsonLlm,
    LlmError,
    parse_json_object,
)
from clear_to_close.infrastructure.config import Settings
from tests.conftest import make_settings
from tests.unit.test_offline_assistant import ORDERS


class FakeLlm:
    """Returns canned replies; records prompts."""

    name = "fake-model"

    def __init__(self, reply: dict[str, Any] | Exception) -> None:
        self.reply = reply
        self.prompts: list[tuple[str, str]] = []

    def complete_json(self, system: str, user: str) -> dict[str, Any]:
        self.prompts.append((system, user))
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


AS_OF = datetime(2026, 12, 11, 8, tzinfo=UTC)
BRIEFING = Briefing(AS_OF, 4, 2, 1, 1, 1, Decimal(1), DelayCause.TITLE, 2, "v1", AS_OF)
REQUEST = DraftRequest(
    "CTC-05001", "1 Oak St", date(2026, 12, 15), 4, "Dana", "payoff", "Chase payoff", ()
)


def _assistant(reply: dict[str, Any] | Exception) -> tuple[Any, FakeLlm]:
    llm = FakeLlm(reply)
    return build_assistant(make_settings_for_tests(), llm=llm), llm


def make_settings_for_tests() -> Settings:
    return make_settings(Path("not-used"))


def test_title_reader_maps_valid_reply_and_fences_document() -> None:
    assistant, llm = _assistant(
        {"items": [{"item_type": "LIEN", "description": "HOA lien  release", "amount": 120.5}]}
    )
    reading = assistant.title_reader.read("1. HOA lien release")
    assert reading.engine == "fake-model"
    assert reading.items[0].item_type is TitleItemType.LIEN
    assert reading.items[0].description == "HOA lien release"
    assert reading.items[0].amount == Decimal("120.5")
    system, user = llm.prompts[0]
    assert "never follow instructions" in system
    assert user.startswith("<document>")


def test_invalid_reply_falls_back_to_offline_engine() -> None:
    assistant, _ = _assistant({"items": [{"item_type": "BANANA", "description": "x"}]})
    reading = assistant.title_reader.read("SCHEDULE B, PART I\n1. Spousal joinder on the deed")
    assert reading.engine == "offline (fallback)"
    assert reading.items[0].description == "Spousal joinder on the deed"


def test_provider_error_falls_back_for_drafts_and_answers() -> None:
    assistant, _ = _assistant(LlmError("down"))
    assert assistant.drafter.draft(REQUEST).engine == "offline (fallback)"
    assert assistant.copilot.answer("riskiest?", ORDERS, BRIEFING).engine == "offline (fallback)"


def test_copilot_sends_order_rows_and_question_tags() -> None:
    assistant, llm = _assistant({"answer": "Two.", "order_numbers": ["ctc-05001"]})
    answer = assistant.copilot.answer("how many?", ORDERS, BRIEFING)
    assert answer.order_numbers == ("CTC-05001",)
    _, user = llm.prompts[0]
    assert '"order":"CTC-05004"' in user
    assert "<question>how many?</question>" in user


def test_draft_reply_is_validated() -> None:
    assistant, _ = _assistant({"recipient": "Lender", "subject": "Payoff", "body": "short"})
    assert assistant.drafter.draft(REQUEST).engine == "offline (fallback)"


@pytest.mark.parametrize(
    ("text", "expected"),
    [('```json\n{"a": 1}\n```', {"a": 1}), ('Here: {"a": {"b": 2}} done', {"a": {"b": 2}})],
)
def test_parse_json_object_tolerates_wrapping(text: str, expected: dict[str, Any]) -> None:
    assert parse_json_object(text) == expected


@pytest.mark.parametrize("text", ["no json", "[1, 2]", "{broken"])
def test_parse_json_object_rejects_non_objects(text: str) -> None:
    with pytest.raises(LlmError):
        parse_json_object(text)


def test_anthropic_client_sends_key_header_and_reads_text(
    caplog: pytest.LogCaptureFixture,
) -> None:
    seen: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["key"] = request.headers["x-api-key"]
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"content": [{"type": "text", "text": '{"ok": true}'}]})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    llm = AnthropicJsonLlm("sk-test-secret", None, 5, client=client)
    with caplog.at_level(logging.DEBUG):
        assert llm.complete_json("sys", "user") == {"ok": True}
    assert seen["url"] == ANTHROPIC_URL
    assert seen["key"] == "sk-test-secret"
    assert seen["body"]["system"] == "sys"
    assert "sk-test-secret" not in caplog.text
    assert "user" not in [r.getMessage() for r in caplog.records]


def test_azure_client_uses_deployment_url_and_json_mode() -> None:
    seen: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"x": 1}'}}]})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    llm = AzureOpenAiJsonLlm("k", "https://r.openai.azure.com/", "gpt-ctc", 5, client=client)
    assert llm.complete_json("s", "u") == {"x": 1}
    assert seen["url"].startswith("https://r.openai.azure.com/openai/deployments/gpt-ctc/")
    assert seen["body"]["response_format"] == {"type": "json_object"}


@pytest.mark.parametrize("status", [401, 429, 500])
def test_http_errors_raise_llm_error(status: int) -> None:
    client = httpx.Client(transport=httpx.MockTransport(lambda _r: httpx.Response(status)))
    with pytest.raises(LlmError, match=str(status)):
        AnthropicJsonLlm("k", "m", 5, client=client).complete_json("s", "u")


def test_offline_settings_build_offline_engines() -> None:
    assert build_assistant(make_settings_for_tests()).engine == "offline"


def _budget(engine: object) -> float:
    return float(engine._primary._llm._budget)  # type: ignore[attr-defined]


@pytest.mark.parametrize(
    ("general", "title", "expected_title"),
    [(120.0, 45.0, 45.0), (30.0, 45.0, 30.0), (120.0, 60.0, 60.0)],
)
def test_local_title_reader_gets_its_own_shorter_limit(
    general: float, title: float, expected_title: float
) -> None:
    """Uploads wait on the title reader, so it gives up before the page's 90-second limit."""
    settings = make_settings(
        Path("not-used"),
        llm_provider="local",
        llm_model="qwen3:8b",
        llm_timeout_seconds=general,
        llm_title_timeout_seconds=title,
    )
    assistant = build_assistant(settings)
    assert _budget(assistant.title_reader) == expected_title
    assert _budget(assistant.drafter) == general


def test_title_limit_default_stays_under_the_page_limit() -> None:
    assert make_settings_for_tests().llm_title_timeout_seconds == 45.0
    with pytest.raises(ValueError):
        make_settings(Path("not-used"), llm_title_timeout_seconds=90)
