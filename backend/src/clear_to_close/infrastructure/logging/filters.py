"""Logging filters: attach the request ID and redact secrets."""

from __future__ import annotations

import logging
import re
from typing import Any

from clear_to_close.application.request_context import get_request_id

REDACTED = "***REDACTED***"
_SENSITIVE_KEY = re.compile(r"(api[_-]?key|token|secret|password|authorization)", re.IGNORECASE)


class RequestIdFilter(logging.Filter):
    """Adds ``request_id`` to every record (``-`` outside a request)."""

    def filter(self, record: logging.LogRecord) -> bool:
        """Attach the current request ID."""
        record.request_id = get_request_id() or "-"
        return True


class RedactSecretsFilter(logging.Filter):
    """Masks values of ``extra`` fields whose names look sensitive."""

    def filter(self, record: logging.LogRecord) -> bool:
        """Redact sensitive extra fields in place."""
        for key, value in list(record.__dict__.items()):
            if _SENSITIVE_KEY.search(key):
                record.__dict__[key] = REDACTED
            elif isinstance(value, dict):
                record.__dict__[key] = redact_mapping(value)
        return True


def redact_mapping(data: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of ``data`` with sensitive keys masked, recursively."""
    redacted: dict[str, Any] = {}
    for key, value in data.items():
        if _SENSITIVE_KEY.search(str(key)):
            redacted[key] = REDACTED
        elif isinstance(value, dict):
            redacted[key] = redact_mapping(value)
        else:
            redacted[key] = value
    return redacted
