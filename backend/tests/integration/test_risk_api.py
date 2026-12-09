"""End to end: generate data, train real models, score, and call the risk API."""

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
from tests.conftest import make_settings, run_migrations

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def scored_client(tmp_path_factory: pytest.TempPathFactory) -> Iterator[TestClient]:
    tmp = tmp_path_factory.mktemp("risk")
    settings = make_settings(tmp, model_dir=tmp / "models")
    run_migrations(settings.sqlalchemy_url)
    container = Container.build(settings)
    config = GeneratorConfig(seed=11, historical_orders=900, open_orders=25)
    with Session(container.engine) as session, session.begin():
        write_dataset(session, SyntheticDataGenerator(config).generate())
        train_models(session, settings.model_dir, datetime(2026, 12, 9, tzinfo=UTC))
    with TestClient(create_app(container=container), raise_server_exceptions=False) as client:
        yield client
    container.close()


@pytest.fixture
def headers() -> dict[str, str]:
    from tests.conftest import TEST_API_KEY  # noqa: PLC0415

    return {"X-API-Key": TEST_API_KEY}


def test_scoring_run_scores_every_open_order(
    scored_client: TestClient, headers: dict[str, str]
) -> None:
    response = scored_client.post("/api/v1/scoring/run", headers=headers)
    assert response.status_code == 200
    assert response.json()["scored"] == 25


def test_briefing_and_queue_are_consistent(
    scored_client: TestClient, headers: dict[str, str]
) -> None:
    scored_client.post("/api/v1/scoring/run", headers=headers)
    briefing = scored_client.get("/api/v1/briefing", headers=headers).json()
    queue = scored_client.get("/api/v1/orders", headers=headers).json()
    assert briefing["open_orders"] == len(queue) == 25
    assert briefing["high"] + briefing["medium"] + briefing["low"] == 25
    high = scored_client.get("/api/v1/orders", params={"tier": "HIGH"}, headers=headers).json()
    assert len(high) == briefing["high"]
    assert all(item["tier"] == "HIGH" for item in high)


def test_dossier_ledger_adds_up_to_the_score(
    scored_client: TestClient, headers: dict[str, str]
) -> None:
    scored_client.post("/api/v1/scoring/run", headers=headers)
    first = scored_client.get("/api/v1/orders", headers=headers).json()[0]
    dossier = scored_client.get(f"/api/v1/orders/{first['order_number']}", headers=headers).json()
    total = dossier["base_rate"] * 100 + sum(f["points"] for f in dossier["factors"])
    assert total == pytest.approx(dossier["summary"]["probability"] * 100, abs=0.1)
    assert dossier["timeline"]
    assert dossier["work_items"]


def test_what_if_returns_before_and_after(
    scored_client: TestClient, headers: dict[str, str]
) -> None:
    first = scored_client.get("/api/v1/orders", headers=headers).json()[0]["order_number"]
    response = scored_client.post(
        f"/api/v1/orders/{first}/what-if",
        json={"resolve": ["payoff", "conditions", "title_requirements"]},
        headers=headers,
    )
    body = response.json()
    assert response.status_code == 200
    assert 0 <= body["after"] <= 1
    assert body["before"] == pytest.approx(
        scored_client.get(f"/api/v1/orders/{first}", headers=headers).json()["summary"][
            "probability"
        ],
        abs=1e-6,
    )


def test_unknown_order_and_bad_input_are_rejected(
    scored_client: TestClient, headers: dict[str, str]
) -> None:
    assert scored_client.get("/api/v1/orders/CTC-99999", headers=headers).status_code == 404
    assert scored_client.get("/api/v1/orders/not-an-order", headers=headers).status_code == 422
    bad = scored_client.post(
        "/api/v1/orders/CTC-00901/what-if", json={"resolve": ["magic"]}, headers=headers
    )
    assert bad.status_code == 422


def test_risk_endpoints_need_the_api_key(scored_client: TestClient) -> None:
    assert scored_client.get("/api/v1/briefing").status_code == 401


def test_scoring_without_a_model_returns_503(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    response = client.post("/api/v1/scoring/run", headers=auth_headers)
    assert response.status_code == 503
    assert response.json()["code"] == "MODEL_NOT_TRAINED"
