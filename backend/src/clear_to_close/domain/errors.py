"""Base error hierarchy. Every error the system raises on purpose derives from AppError."""

from __future__ import annotations

from typing import Any


class AppError(Exception):
    """Base class for expected, handled errors.

    ``code`` is a stable, machine-readable identifier clients can rely on.
    ``message`` must be safe to show to users: no secrets, paths or personal data.
    """

    default_code = "APP_ERROR"

    def __init__(
        self,
        message: str,
        *,
        code: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code or self.default_code
        self.details: dict[str, Any] = details or {}


class DomainError(AppError):
    """A business rule was violated."""

    default_code = "DOMAIN_RULE_VIOLATION"


class DomainValidationError(DomainError):
    """A value does not satisfy a domain invariant."""

    default_code = "DOMAIN_VALIDATION_FAILED"
