"""Authentication dependency (ADR-0006).

Routers depend on ``require_api_key``; replacing it with OAuth 2.0 later does not change them.
"""

from __future__ import annotations

import secrets
from typing import Annotated

from fastapi import Depends, Security
from fastapi.security import APIKeyHeader

from clear_to_close.api.dependencies import get_expected_api_key
from clear_to_close.application.errors import AuthenticationError

API_KEY_HEADER = "X-API-Key"
_api_key_scheme = APIKeyHeader(name=API_KEY_HEADER, auto_error=False)


def require_api_key(
    provided: Annotated[str | None, Security(_api_key_scheme)],
    expected: Annotated[str, Depends(get_expected_api_key)],
) -> str:
    """Reject the request unless it carries the configured API key."""
    if provided is None or not secrets.compare_digest(provided.encode(), expected.encode()):
        raise AuthenticationError("A valid API key is required.", code="INVALID_API_KEY")
    return "api-key"


Authenticated = Annotated[str, Depends(require_api_key)]
"""Use as a router parameter type to protect an endpoint and receive the actor name."""
