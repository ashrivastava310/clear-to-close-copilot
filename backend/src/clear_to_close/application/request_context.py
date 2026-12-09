"""Per-request context (correlation ID) shared by logging and the API layer.

Uses a ContextVar so each request, thread or task sees its own value.
"""

from __future__ import annotations

from contextvars import ContextVar

_request_id: ContextVar[str | None] = ContextVar("request_id", default=None)


def get_request_id() -> str | None:
    """Return the current request's correlation ID, if any."""
    return _request_id.get()


def set_request_id(request_id: str | None) -> object:
    """Set the correlation ID and return a token for reset_request_id()."""
    return _request_id.set(request_id)


def reset_request_id(token: object) -> None:
    """Restore the previous correlation ID."""
    _request_id.reset(token)  # type: ignore[arg-type]
