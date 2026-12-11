"""Risk explanation endpoint (ADR-0012): off by default, offline engine when on."""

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
def setup(tmp_path_factory: pytest.TempPathFactory) -> Iterator[tuple[TestClient, Container]]:
    tmp = tmp_path_factory.mktemp("explanation")
    settings = make_settings(tmp, model_dir=tmp / "models", risk_explanation_enabled=True)
    run_migrations(settings.sqlalchemy_url)
    container = Container.build(settings)
    config = GeneratorConfig(seed=7, historical_orders=900, open_orders=20)
    with Session(container.engine) as session, session.begin():
        write_dataset(session, SyntheticDataGenerator(config).generate())
        train_models(session, settings.model_dir, datetime(2026, 12, 9, tzinfo=UTC))
    with TestClient(create_app(container=container), raise_server_exceptions=False) as client:
        assert client.post("/api/v1/scoring/run", headers=HEADERS).status_code == 200
        yield client, container
    container.close()


@pytest.fixture(scope="module")
def client(setup: tuple[TestClient, Container]) -> TestClient:
    return setup[0]


@pytest.fixture(scope="module")
def order_number(client: TestClient) -> str:
    return str(client.get("/api/v1/orders", headers=HEADERS).json()[0]["order_number"])


def _url(order_number: str) -> str:
    return f"/api/v1/orders/{order_number}/risk-explanation"


def test_explanation_requires_api_key(client: TestClient, order_number: str) -> None:
    assert client.get(_url(order_number)).status_code == 401


def test_explanation_quotes_the_dossiers_own_score(client: TestClient, order_number: str) -> None:
    dossier = client.get(f"/api/v1/orders/{order_number}", headers=HEADERS).json()
    response = client.get(_url(order_number), headers=HEADERS)
    assert response.status_code == 200
    body = response.json()
    assert body["order_number"] == order_number
    assert body["engine"] == "offline"
    assert f"{round(dossier['summary']['probability'] * 100)}%" in body["summary"]
    assert body["next_step"]
    assert all({"key", "title", "source"} <= set(s) for s in body["sources"])


def test_explanation_does_not_change_the_score(client: TestClient, order_number: str) -> None:
    before = client.get(f"/api/v1/orders/{order_number}", headers=HEADERS).json()
    client.get(_url(order_number), headers=HEADERS)
    after = client.get(f"/api/v1/orders/{order_number}", headers=HEADERS).json()
    assert after["summary"]["probability"] == before["summary"]["probability"]


def test_unknown_order_is_404(client: TestClient) -> None:
    response = client.get(_url("CTC-09999"), headers=HEADERS)
    assert response.status_code == 404
    assert response.json()["code"] == "ORDER_NOT_FOUND"


def test_feature_off_is_404_with_its_own_code(
    setup: tuple[TestClient, Container], order_number: str
) -> None:
    client, container = setup
    on = container.settings
    container.settings = on.model_copy(update={"risk_explanation_enabled": False})
    try:
        response = client.get(_url(order_number), headers=HEADERS)
    finally:
        container.settings = on
    assert response.status_code == 404
    assert response.json()["code"] == "FEATURE_DISABLED"


def test_warm_demo_opens_the_demo_screens(setup: tuple[TestClient, Container]) -> None:
    from clear_to_close.cli.warm_demo import warm  # noqa: PLC0415

    client, container = setup
    client.headers.update(HEADERS)
    lines: list[str] = []
    picked = warm(client, 2, say=lines.append)
    assert len(picked) == 2
    assert any("explanation by offline" in line for line in lines)
    assert all((n, d) for (n, d) in container.explanations)  # explanations are cached
    assert {n for n, _ in container.explanations} >= set(picked)
