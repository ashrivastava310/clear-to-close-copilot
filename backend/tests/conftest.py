"""Shared test fixtures."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine

from clear_to_close.api.dependencies import Container
from clear_to_close.api.main import create_app
from clear_to_close.infrastructure.config import Environment, Settings
from clear_to_close.infrastructure.synthetic.generator import GeneratorConfig

BACKEND_DIR = Path(__file__).resolve().parents[1]
TEST_API_KEY = "test-api-key-0123456789"


class FixedClock:
    """Clock that always returns the same instant."""

    def __init__(self, instant: datetime | None = None) -> None:
        self.instant = instant or datetime(2026, 12, 12, 9, 0, tzinfo=UTC)

    def now(self) -> datetime:
        return self.instant


def make_settings(tmp_path: Path, **overrides: object) -> Settings:
    values: dict[str, object] = {
        "environment": Environment.TEST,
        "database_url": f"sqlite:///{(tmp_path / 'test.db').as_posix()}",
        "api_key": TEST_API_KEY,
        "upload_dir": tmp_path / "uploads",
        "log_format": "console",
        # Tests build their data around the generator's fixed snapshot, so pin the clock to it
        # (the app's own default is the real time).
        "demo_as_of": GeneratorConfig().as_of,
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)  # type: ignore[call-arg,arg-type]


def run_migrations(database_url: str) -> None:
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "head")


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return make_settings(tmp_path)


@pytest.fixture
def container(settings: Settings) -> Iterator[Container]:
    run_migrations(settings.sqlalchemy_url)
    built = Container.build(settings)
    built.clock = FixedClock()
    yield built
    built.close()


@pytest.fixture
def engine(container: Container) -> Engine:
    return container.engine


@pytest.fixture
def app(container: Container) -> FastAPI:
    return create_app(container=container)


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


@pytest.fixture
def auth_headers() -> dict[str, str]:
    return {"X-API-Key": TEST_API_KEY}
