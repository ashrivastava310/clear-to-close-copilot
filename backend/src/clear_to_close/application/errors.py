"""Errors raised by use cases. Mapped to HTTP status codes in api/errors.py."""

from __future__ import annotations

from clear_to_close.domain.errors import AppError


class NotFoundError(AppError):
    """A requested resource does not exist."""

    default_code = "NOT_FOUND"


class ConflictError(AppError):
    """The request conflicts with the current state (duplicate, stale update)."""

    default_code = "CONFLICT"


class InvalidInputError(AppError):
    """Input passed schema validation but fails a use-case-level check."""

    default_code = "INVALID_INPUT"


class AuthenticationError(AppError):
    """The caller is not authenticated."""

    default_code = "UNAUTHENTICATED"


class ExternalServiceError(AppError):
    """A dependency (database, model, LLM provider) failed or is unavailable."""

    default_code = "EXTERNAL_SERVICE_ERROR"
