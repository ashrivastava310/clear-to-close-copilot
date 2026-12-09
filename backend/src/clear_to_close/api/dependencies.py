"""Composition root: the only API module that wires infrastructure into use cases.

FastAPI dependencies read shared objects from ``app.state.container``, which is built once in
``main.create_app``. Tests replace the container or override these functions.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from fastapi import Request
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from clear_to_close import __version__
from clear_to_close.application.ports import Clock, HealthProbe
from clear_to_close.application.use_cases.check_readiness import CheckReadiness
from clear_to_close.application.use_cases.risk import (
    GetBriefing,
    GetOrderDossier,
    GetRiskQueue,
    ScoreOpenOrders,
    SimulateWhatIf,
)
from clear_to_close.infrastructure.clock import FixedClock, SystemClock
from clear_to_close.infrastructure.config import Settings
from clear_to_close.infrastructure.ml.provider import ActiveModelProvider
from clear_to_close.infrastructure.persistence.database import (
    create_db_engine,
    create_session_factory,
)
from clear_to_close.infrastructure.persistence.health import DatabaseHealthProbe
from clear_to_close.infrastructure.persistence.order_store import SqlAlchemyOrderStore
from clear_to_close.infrastructure.persistence.unit_of_work import SqlAlchemyUnitOfWork


@dataclass
class Container:
    """Long-lived objects shared by all requests."""

    settings: Settings
    engine: Engine
    session_factory: sessionmaker[Session]
    models: ActiveModelProvider
    clock: Clock = field(default_factory=SystemClock)

    @classmethod
    def build(cls, settings: Settings) -> Container:
        """Create all long-lived objects from settings."""
        engine = create_db_engine(settings.sqlalchemy_url, echo=settings.database_echo)
        sessions = create_session_factory(engine)
        clock: Clock = FixedClock(settings.demo_as_of) if settings.demo_as_of else SystemClock()
        return cls(
            settings=settings,
            engine=engine,
            session_factory=sessions,
            models=ActiveModelProvider(sessions, settings.model_dir),
            clock=clock,
        )

    def store(self) -> SqlAlchemyOrderStore:
        """Order store bound to this container's database."""
        return SqlAlchemyOrderStore(self.session_factory)

    def health_probes(self) -> list[HealthProbe]:
        """Dependencies checked by the readiness endpoint."""
        return [DatabaseHealthProbe(self.engine)]

    def close(self) -> None:
        """Release resources on shutdown."""
        self.engine.dispose()


def get_container(request: Request) -> Container:
    """The application's container."""
    container: Container = request.app.state.container
    return container


def get_settings(request: Request) -> Settings:
    """Current settings."""
    return get_container(request).settings


def get_unit_of_work(request: Request) -> SqlAlchemyUnitOfWork:
    """A fresh Unit of Work for one request."""
    return SqlAlchemyUnitOfWork(get_container(request).session_factory)


def get_check_readiness(request: Request) -> CheckReadiness:
    """Readiness use case wired with real probes."""
    container = get_container(request)
    return CheckReadiness(probes=container.health_probes(), clock=container.clock)


def get_expected_api_key(request: Request) -> str:
    """The API key callers must present."""
    return get_settings(request).api_key.get_secret_value()


@dataclass(frozen=True, slots=True)
class ServiceInfo:
    """Non-sensitive facts about the running service."""

    name: str
    version: str
    environment: str


def get_service_info(request: Request) -> ServiceInfo:
    """Name, version and environment of the running service."""
    settings = get_settings(request)
    return ServiceInfo(
        name=settings.app_name, version=__version__, environment=settings.environment.value
    )


def get_score_open_orders(request: Request) -> ScoreOpenOrders:
    """Scoring use case."""
    c = get_container(request)
    return ScoreOpenOrders(c.store(), c.models, c.clock)


def get_risk_queue(request: Request) -> GetRiskQueue:
    """Risk queue use case."""
    c = get_container(request)
    return GetRiskQueue(c.store(), c.clock)


def get_briefing(request: Request) -> GetBriefing:
    """Briefing use case."""
    c = get_container(request)
    return GetBriefing(c.store(), c.clock)


def get_order_dossier(request: Request) -> GetOrderDossier:
    """Order dossier use case."""
    c = get_container(request)
    return GetOrderDossier(c.store(), c.clock)


def get_simulate_what_if(request: Request) -> SimulateWhatIf:
    """What-if use case."""
    c = get_container(request)
    return SimulateWhatIf(c.store(), c.models, c.clock)
