"""RFC 7807 problem details, the single error response format."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class FieldError(BaseModel):
    """One invalid input field."""

    field: str = Field(description="Dotted path to the field, e.g. body.loan_amount")
    message: str


class ProblemDetail(BaseModel):
    """Error response body (media type application/problem+json)."""

    type: str = Field(default="about:blank", description="URI identifying the problem type")
    title: str = Field(description="Short, human-readable summary")
    status: int = Field(description="HTTP status code")
    detail: str = Field(description="Explanation specific to this occurrence")
    code: str = Field(description="Stable machine-readable error code")
    request_id: str | None = Field(default=None, description="Correlation ID for support")
    errors: list[FieldError] | None = Field(default=None, description="Field-level errors")
    extra: dict[str, Any] | None = Field(default=None, description="Additional safe context")
