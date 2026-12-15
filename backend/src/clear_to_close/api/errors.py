"""Centralized exception handling: every error leaves the API as RFC 7807 problem+json.

This is the only place that maps exceptions to HTTP status codes. Routers and use cases
raise; they never build error responses themselves.
"""

from __future__ import annotations

import logging
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from clear_to_close.api.schemas.problem import FieldError, ProblemDetail
from clear_to_close.application.errors import (
    AuthenticationError,
    ConflictError,
    ExternalServiceError,
    InvalidInputError,
    NotFoundError,
)
from clear_to_close.application.request_context import get_request_id
from clear_to_close.domain.errors import AppError, DomainError

logger = logging.getLogger(__name__)

PROBLEM_JSON = "application/problem+json"

# Most specific classes first; the first match wins.
_STATUS_BY_ERROR: tuple[tuple[type[AppError], HTTPStatus], ...] = (
    (AuthenticationError, HTTPStatus.UNAUTHORIZED),
    (NotFoundError, HTTPStatus.NOT_FOUND),
    (ConflictError, HTTPStatus.CONFLICT),
    (InvalidInputError, HTTPStatus.UNPROCESSABLE_ENTITY),
    (DomainError, HTTPStatus.UNPROCESSABLE_ENTITY),
    (ExternalServiceError, HTTPStatus.SERVICE_UNAVAILABLE),
)


def status_for(error: AppError) -> HTTPStatus:
    """HTTP status for an application error (500 if unmapped)."""
    for error_type, status in _STATUS_BY_ERROR:
        if isinstance(error, error_type):
            return status
    return HTTPStatus.INTERNAL_SERVER_ERROR


def _problem_response(
    status: HTTPStatus,
    *,
    detail: str,
    code: str,
    errors: list[FieldError] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    body = ProblemDetail(
        title=status.phrase,
        status=status.value,
        detail=detail,
        code=code,
        request_id=get_request_id(),
        errors=errors,
    )
    return JSONResponse(
        status_code=status.value,
        content=body.model_dump(exclude_none=True),
        media_type=PROBLEM_JSON,
        headers=headers,
    )


async def _handle_app_error(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, AppError)  # noqa: S101 - guaranteed by registration
    status = status_for(exc)
    log = logger.error if status >= HTTPStatus.INTERNAL_SERVER_ERROR else logger.info
    log("Request failed", extra={"error_code": exc.code, "status": status.value})
    headers = {"WWW-Authenticate": "ApiKey"} if status is HTTPStatus.UNAUTHORIZED else None
    return _problem_response(status, detail=exc.message, code=exc.code, headers=headers)


async def _handle_validation_error(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)  # noqa: S101
    errors = [
        FieldError(field=".".join(str(part) for part in err["loc"]), message=err["msg"])
        for err in exc.errors()
    ]
    return _problem_response(
        HTTPStatus.UNPROCESSABLE_ENTITY,
        detail="The request contains invalid fields.",
        code="VALIDATION_FAILED",
        errors=errors,
    )


async def _handle_http_exception(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)  # noqa: S101
    status = HTTPStatus(exc.status_code)
    return _problem_response(
        status,
        detail=str(exc.detail) if exc.detail else status.description,
        code=status.name,
        headers=dict(exc.headers) if exc.headers else None,
    )


# "no such table" is SQLite's wording, "Invalid object name" SQL Server's (error 208).
_MISSING_TABLE = ("no such table", "invalid object name")


def is_missing_table(exc: BaseException) -> bool:
    """True when the database has no schema yet (a fresh database that was never set up)."""
    seen: BaseException | None = exc
    while seen is not None:
        if type(seen).__name__ in {"OperationalError", "ProgrammingError"} and any(
            marker in str(seen).lower() for marker in _MISSING_TABLE
        ):
            return True
        seen = seen.__cause__ or seen.__context__
    return False


async def handle_unexpected(_request: Request, exc: Exception) -> JSONResponse:
    if is_missing_table(exc):
        logger.error("The database has no tables yet: %s", type(exc).__name__)
        return _problem_response(
            HTTPStatus.SERVICE_UNAVAILABLE,
            detail=(
                "The database isn't set up yet. In backend, run: alembic upgrade head, then "
                "python -m clear_to_close.cli.generate_data --reset and "
                "python -m clear_to_close.cli.train_models (README, step 1)."
            ),
            code="DATABASE_NOT_READY",
        )
    # Full details go to the log only; the client gets a generic message and the request ID.
    logger.exception("Unhandled exception", exc_info=exc)
    return _problem_response(
        HTTPStatus.INTERNAL_SERVER_ERROR,
        detail="An unexpected error occurred. Quote the request ID when reporting it.",
        code="INTERNAL_ERROR",
    )


def register_error_handlers(app: FastAPI) -> None:
    """Install all exception handlers on the application."""
    app.add_exception_handler(AppError, _handle_app_error)
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
    app.add_exception_handler(StarletteHTTPException, _handle_http_exception)
    app.add_exception_handler(Exception, handle_unexpected)
