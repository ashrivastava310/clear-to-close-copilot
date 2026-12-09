"""Train the delay and cause models, then score every open order.

Usage (from backend/, venv active):
    python -m clear_to_close.cli.train_models
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from clear_to_close.application.use_cases.risk import ScoreOpenOrders
from clear_to_close.infrastructure.clock import FixedClock, SystemClock
from clear_to_close.infrastructure.config import Settings
from clear_to_close.infrastructure.logging import configure_logging
from clear_to_close.infrastructure.ml.provider import ActiveModelProvider
from clear_to_close.infrastructure.ml.training import train_models
from clear_to_close.infrastructure.persistence.database import (
    create_db_engine,
    create_session_factory,
)
from clear_to_close.infrastructure.persistence.order_store import SqlAlchemyOrderStore

logger = logging.getLogger("clear_to_close.cli.train_models")


def main() -> int:
    """Entry point. Errors are logged with their traceback, so they appear in setup logs."""
    settings = Settings()
    configure_logging(settings)
    try:
        return _run(settings)
    except Exception:
        logger.exception("Model training failed")
        return 1


def _run(settings: Settings) -> int:
    engine = create_db_engine(settings.sqlalchemy_url)
    sessions = create_session_factory(engine)
    with Session(engine) as session, session.begin():
        result = train_models(session, settings.model_dir, datetime.now(UTC))
    logger.info(
        "Synthetic-data metrics (not real-world accuracy)",
        extra={
            "version": result.version,
            **{f"delay_{k}": round(v, 3) for k, v in result.delay_metrics.items()},
            "cause_test_accuracy": round(result.cause_metrics["test_accuracy"], 3),
        },
    )
    clock = FixedClock(settings.demo_as_of) if settings.demo_as_of else SystemClock()
    scored, version = ScoreOpenOrders(
        SqlAlchemyOrderStore(sessions), ActiveModelProvider(sessions, settings.model_dir), clock
    ).execute()
    logger.info("Open orders scored", extra={"orders": scored, "model_version": version})
    engine.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
