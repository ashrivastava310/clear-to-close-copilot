"""Logging filters and formatters."""

from __future__ import annotations

import json
import logging

from clear_to_close.application.request_context import reset_request_id, set_request_id
from clear_to_close.infrastructure.logging.filters import (
    REDACTED,
    RedactSecretsFilter,
    RequestIdFilter,
    redact_mapping,
)
from clear_to_close.infrastructure.logging.formatters import JsonFormatter


def _record(**extra: object) -> logging.LogRecord:
    record = logging.LogRecord("test", logging.INFO, __file__, 1, "hello", None, None)
    record.__dict__.update(extra)
    return record


def test_redact_filter_masks_sensitive_extra_fields() -> None:
    record = _record(api_key="secret-value", order_id=7)
    RedactSecretsFilter().filter(record)
    assert record.__dict__["api_key"] == REDACTED
    assert record.__dict__["order_id"] == 7


def test_redact_mapping_masks_nested_keys() -> None:
    data = {"outer": {"Authorization": "Bearer x", "keep": 1}}
    assert redact_mapping(data) == {"outer": {"Authorization": REDACTED, "keep": 1}}


def test_json_formatter_includes_request_id_and_extras() -> None:
    token = set_request_id("req-123")
    try:
        record = _record(order_id=42)
        RequestIdFilter().filter(record)
        payload = json.loads(JsonFormatter().format(record))
    finally:
        reset_request_id(token)
    assert payload["request_id"] == "req-123"
    assert payload["order_id"] == 42
    assert payload["message"] == "hello"
