"""Insights endpoint (Phase 6) against a trained synthetic dataset."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from clear_to_close.api.dependencies import Container
from clear_to_close.api.main import create_app
from clear_to_close.cli.generate_data import write_dataset
from clear_to_close.infrastructure.ml.training import train_models
from clear_to_close.infrastructure.synthetic.generator import (
    GeneratorConfig,
    SyntheticDataGenerator,
)
from tests.conftest import TEST_API_KEY, make_settings, run_migrations

pytestmark = pytest.mark.integration
HEADERS = {"X-API-Key": TEST_API_KEY}


@pytest.fixture(scope="module")
def client(tmp_path_factory: pytest.TempPathFactory) -> Iterator[TestClient]:
    tmp = tmp_path_factory.mktemp("insights")
    settings = make_settings(tmp, model_dir=tmp / "models")
    run_migrations(settings.sqlalchemy_url)
    container = Container.build(settings)
    config = GeneratorConfig(seed=11, historical_orders=900, open_orders=25)
    with Session(container.engine) as session, session.begin():
        write_dataset(session, SyntheticDataGenerator(config).generate())
        train_models(session, settings.model_dir, datetime(2026, 12, 9, tzinfo=UTC))
    with TestClient(create_app(container=container), raise_server_exceptions=False) as c:
        assert c.post("/api/v1/scoring/run", headers=HEADERS).status_code == 200
        yield c
    container.close()


def test_insights_requires_api_key(client: TestClient) -> None:
    assert client.get("/api/v1/insights").status_code == 401


def test_insights_add_up(client: TestClient) -> None:
    response = client.get("/api/v1/insights", headers=HEADERS)
    assert response.status_code == 200
    body = response.json()
    history = body["history"]
    assert history["closed_orders"] == 900
    assert sum(c["orders"] for c in history["causes"]) == history["delayed_orders"]
    assert sum(r["orders"] for r in history["by_loan_type"]) == 900
    assert sum(r["orders"] for r in history["by_processor"]) == 900
    assert len(history["by_county"]) <= 8

    open_orders = len(client.get("/api/v1/orders", headers=HEADERS).json())
    assert sum(p["open_orders"] for p in body["processors"]) == open_orders
    assert len(body["pipeline"]) == 6

    model = body["model"]
    assert 0.5 < model["auc"] <= 1
    assert model["calibration"]
    assert sum(b["orders"] for b in model["calibration"]) == model["test_orders"]
    assert model["drivers"][0]["label"]
    assert 0.99 < sum(d["share"] for d in model["drivers"]) <= 1.0 or len(model["drivers"]) == 8
