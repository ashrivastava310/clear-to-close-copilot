"""Health endpoints."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from clear_to_close.api.dependencies import Container

pytestmark = pytest.mark.integration


def test_live_returns_ok(client: TestClient) -> None:
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_with_database_returns_200(client: TestClient) -> None:
    response = client.get("/health/ready")
    body = response.json()
    assert response.status_code == 200
    assert body["ready"] is True
    assert body["dependencies"] == [{"name": "database", "healthy": True}]


def test_ready_without_database_returns_503(client: TestClient, container: Container) -> None:
    container.engine = create_engine("sqlite:////nonexistent-dir/x/y.db")
    response = client.get("/health/ready")
    assert response.status_code == 503
    assert response.json()["ready"] is False
