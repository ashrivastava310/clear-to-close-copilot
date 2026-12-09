"""Centralized error handling produces problem+json for every failure."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

from clear_to_close.application.errors import ConflictError, NotFoundError
from clear_to_close.domain.errors import DomainValidationError

pytestmark = pytest.mark.integration


class _Payload(BaseModel):
    amount: int = Field(gt=0)


@pytest.fixture
def app_with_failing_routes(app: FastAPI) -> FastAPI:
    def not_found() -> None:
        raise NotFoundError("Order 99 was not found.", code="ORDER_NOT_FOUND")

    def conflict() -> None:
        raise ConflictError("Duplicate upload.")

    def domain() -> None:
        raise DomainValidationError("Bad probability.", code="INVALID_PROBABILITY")

    def crash() -> None:
        raise RuntimeError("secret internal detail")

    def validate(payload: _Payload) -> _Payload:
        return payload

    app.add_api_route("/test/not-found", not_found)
    app.add_api_route("/test/conflict", conflict)
    app.add_api_route("/test/domain", domain)
    app.add_api_route("/test/crash", crash)
    app.add_api_route("/test/validate", validate, methods=["POST"])
    return app


@pytest.fixture
def failing_client(app_with_failing_routes: FastAPI) -> TestClient:
    return TestClient(app_with_failing_routes, raise_server_exceptions=False)


@pytest.mark.parametrize(
    ("path", "status", "code"),
    [
        ("/test/not-found", 404, "ORDER_NOT_FOUND"),
        ("/test/conflict", 409, "CONFLICT"),
        ("/test/domain", 422, "INVALID_PROBABILITY"),
    ],
)
def test_app_errors_map_to_status_and_code(
    failing_client: TestClient, path: str, status: int, code: str
) -> None:
    response = failing_client.get(path)
    body = response.json()
    assert response.status_code == status
    assert response.headers["content-type"] == "application/problem+json"
    assert body["code"] == code
    assert body["status"] == status
    assert body["request_id"] == response.headers["X-Request-ID"]


def test_unexpected_error_hides_details_and_keeps_request_id(failing_client: TestClient) -> None:
    response = failing_client.get("/test/crash", headers={"X-Request-ID": "trace-500"})
    body = response.json()
    assert response.status_code == 500
    assert body["code"] == "INTERNAL_ERROR"
    assert "secret internal detail" not in response.text
    assert body["request_id"] == "trace-500"


def test_validation_error_lists_fields(failing_client: TestClient) -> None:
    response = failing_client.post("/test/validate", json={"amount": -5})
    body = response.json()
    assert response.status_code == 422
    assert body["code"] == "VALIDATION_FAILED"
    assert body["errors"][0]["field"] == "body.amount"


def test_unknown_route_returns_problem_404(client: TestClient) -> None:
    response = client.get("/does-not-exist")
    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["code"] == "NOT_FOUND"
