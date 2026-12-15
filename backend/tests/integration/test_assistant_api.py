"""End to end: sample commitment → upload → new title items → re-score; drafts; Ask the Copilot."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas
from sqlalchemy import select
from sqlalchemy.orm import Session

from clear_to_close.api.dependencies import Container
from clear_to_close.api.main import create_app
from clear_to_close.cli.generate_data import write_dataset
from clear_to_close.infrastructure.ml.training import train_models
from clear_to_close.infrastructure.persistence.models import AuditLogModel, DocumentUploadModel
from clear_to_close.infrastructure.synthetic.generator import (
    GeneratorConfig,
    SyntheticDataGenerator,
)
from tests.conftest import TEST_API_KEY, make_settings, run_migrations

pytestmark = pytest.mark.integration
HEADERS = {"X-API-Key": TEST_API_KEY}


@pytest.fixture(scope="module")
def setup(tmp_path_factory: pytest.TempPathFactory) -> Iterator[tuple[TestClient, Container]]:
    tmp = tmp_path_factory.mktemp("assistant")
    settings = make_settings(tmp, model_dir=tmp / "models", max_upload_bytes=200_000)
    run_migrations(settings.sqlalchemy_url)
    container = Container.build(settings)
    config = GeneratorConfig(seed=11, historical_orders=900, open_orders=25)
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
    queue = client.get("/api/v1/orders", headers=HEADERS).json()
    return str(queue[0]["order_number"])


def test_status_reports_offline_engine(client: TestClient) -> None:
    body = client.get("/api/v1/assistant/status", headers=HEADERS).json()
    assert body == {"engine": "offline", "external": False}


def test_endpoints_require_api_key(client: TestClient, order_number: str) -> None:
    assert client.post("/api/v1/copilot/ask", json={"question": "hi"}).status_code == 401
    assert client.get(f"/api/v1/orders/{order_number}/sample-commitment").status_code == 401


def test_sample_commitment_download(client: TestClient, order_number: str) -> None:
    response = client.get(f"/api/v1/orders/{order_number}/sample-commitment", headers=HEADERS)
    assert response.status_code == 200
    assert response.text.startswith("SYNTHETIC SAMPLE")
    assert "attachment" in response.headers["content-disposition"]


def test_reading_a_commitment_adds_items_once_and_rescores(
    setup: tuple[TestClient, Container], order_number: str
) -> None:
    client, container = setup
    text = client.get(f"/api/v1/orders/{order_number}/sample-commitment", headers=HEADERS).content
    url = f"/api/v1/orders/{order_number}/title-commitment"

    first = client.post(url, headers=HEADERS, files={"file": ("../../evil.txt", text)})
    assert first.status_code == 200, first.text
    body = first.json()
    assert body["file_name"] == "evil.txt"
    assert body["new_items"] >= 1
    assert body["probability_after"] is not None
    assert any(i["item_type"] == "EXCEPTION" for i in body["items"])

    again = client.post(url, headers=HEADERS, files={"file": ("c.txt", text)}).json()
    assert again["new_items"] == 0

    dossier = client.get(f"/api/v1/orders/{order_number}", headers=HEADERS).json()
    assert dossier["summary"]["probability"] == pytest.approx(body["probability_after"])
    with Session(container.engine) as session:
        uploads = session.scalars(select(DocumentUploadModel)).all()
        assert len(uploads) == 2
        assert all(u.stored_file_name != "evil.txt" for u in uploads)
        assert (container.settings.upload_dir / uploads[0].stored_file_name).exists()
        audit = session.scalars(
            select(AuditLogModel).where(AuditLogModel.action == "TITLE_COMMITMENT_READ")
        ).all()
        assert len(audit) == 2


def test_reading_a_text_pdf(client: TestClient, order_number: str) -> None:
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer)
    pdf.drawString(72, 720, "SCHEDULE B, PART I - REQUIREMENTS")
    pdf.drawString(72, 700, "1. Spousal joinder on the deed from the seller's spouse")
    pdf.save()
    response = client.post(
        f"/api/v1/orders/{order_number}/title-commitment",
        headers=HEADERS,
        files={"file": ("c.pdf", buffer.getvalue(), "application/pdf")},
    )
    assert response.status_code == 200, response.text
    assert response.json()["items"][0]["description"].startswith("Spousal joinder")


@pytest.mark.parametrize(
    ("name", "content", "code"),
    [
        ("virus.exe", b"MZ...", "UNSUPPORTED_FILE_TYPE"),
        ("fake.pdf", b"not a pdf", "INVALID_PDF"),
        ("empty.txt", b"", "EMPTY_FILE"),
        ("big.txt", b"x" * 200_001, "FILE_TOO_LARGE"),
        ("latin.txt", "Café".encode("latin-1"), "INVALID_TEXT_ENCODING"),
        ("blank.txt", b"   \n  ", "NO_TEXT"),
    ],
)
def test_bad_uploads_are_rejected(
    client: TestClient, order_number: str, name: str, content: bytes, code: str
) -> None:
    response = client.post(
        f"/api/v1/orders/{order_number}/title-commitment",
        headers=HEADERS,
        files={"file": (name, content)},
    )
    assert response.status_code == 422
    assert response.json()["code"] == code


def test_unknown_order_is_404(client: TestClient) -> None:
    response = client.post(
        "/api/v1/orders/CTC-99999/title-commitment",
        headers=HEADERS,
        files={"file": ("c.txt", b"1. x")},
    )
    assert response.status_code == 404


def test_draft_email(client: TestClient, order_number: str) -> None:
    response = client.post(
        f"/api/v1/orders/{order_number}/drafts", headers=HEADERS, json={"action": "payoff"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["subject"].startswith(order_number)
    assert body["engine"] == "offline"


def test_quick_draft_uses_the_instant_template(client: TestClient, order_number: str) -> None:
    response = client.post(
        f"/api/v1/orders/{order_number}/drafts",
        headers=HEADERS,
        json={"action": "payoff", "quick": True},
    )
    assert response.status_code == 200
    assert response.json()["engine"] == "offline"


def test_draft_rejects_unknown_action(client: TestClient, order_number: str) -> None:
    response = client.post(
        f"/api/v1/orders/{order_number}/drafts", headers=HEADERS, json={"action": "bribe"}
    )
    assert response.status_code == 422


def test_ask_copilot_cites_existing_orders(client: TestClient) -> None:
    response = client.post(
        "/api/v1/copilot/ask", headers=HEADERS, json={"question": "what are the riskiest orders?"}
    )
    assert response.status_code == 200
    body = response.json()
    queue = {o["order_number"] for o in client.get("/api/v1/orders", headers=HEADERS).json()}
    assert body["order_numbers"]
    assert set(body["order_numbers"]) <= queue


def test_ask_copilot_validates_question(client: TestClient) -> None:
    response = client.post("/api/v1/copilot/ask", headers=HEADERS, json={"question": "x" * 501})
    assert response.status_code == 422
