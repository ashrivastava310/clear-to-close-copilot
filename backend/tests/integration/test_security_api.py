"""Authentication, security headers and request correlation."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.integration

INFO_URL = "/api/v1/system/info"


def test_protected_endpoint_without_key_returns_401_problem(client: TestClient) -> None:
    response = client.get(INFO_URL)
    assert response.status_code == 401
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["code"] == "INVALID_API_KEY"
    assert response.headers["WWW-Authenticate"] == "ApiKey"


def test_protected_endpoint_with_wrong_key_returns_401(client: TestClient) -> None:
    response = client.get(INFO_URL, headers={"X-API-Key": "wrong-key-value-123456"})
    assert response.status_code == 401


def test_protected_endpoint_with_valid_key_returns_info(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    response = client.get(INFO_URL, headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["environment"] == "test"
    assert body["synthetic_data_only"] is True


def test_every_response_has_security_headers(client: TestClient) -> None:
    response = client.get("/health/live")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "default-src 'none'" in response.headers["Content-Security-Policy"]


def test_request_id_is_generated_when_missing(client: TestClient) -> None:
    response = client.get("/health/live")
    assert len(response.headers["X-Request-ID"]) == 32


def test_safe_request_id_is_echoed(client: TestClient) -> None:
    response = client.get("/health/live", headers={"X-Request-ID": "demo-req-1"})
    assert response.headers["X-Request-ID"] == "demo-req-1"


def test_unsafe_request_id_is_replaced(client: TestClient) -> None:
    response = client.get("/health/live", headers={"X-Request-ID": "bad id<script>"})
    assert response.headers["X-Request-ID"] != "bad id<script>"
