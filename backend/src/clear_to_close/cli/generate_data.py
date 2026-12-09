"""Generate the synthetic dataset into the configured database.

Usage (from backend/, venv active):
    python -m clear_to_close.cli.generate_data --reset
    python -m clear_to_close.cli.generate_data --reset --seed 7 --history 3000 --open 60
"""

from __future__ import annotations

import argparse
import logging
from collections import Counter
from datetime import UTC, date, datetime, time

from sqlalchemy import delete
from sqlalchemy.orm import Session

from clear_to_close.infrastructure.config import Settings
from clear_to_close.infrastructure.logging import configure_logging
from clear_to_close.infrastructure.persistence import models as m
from clear_to_close.infrastructure.persistence.database import create_db_engine
from clear_to_close.infrastructure.synthetic.generator import (
    GeneratedDataset,
    GeneratorConfig,
    SyntheticDataGenerator,
)

logger = logging.getLogger("clear_to_close.cli.generate_data")

# Children first, so foreign keys are never violated.
_TABLES_IN_DELETE_ORDER = (
    m.RecommendedActionModel,
    m.PredictionFactorModel,
    m.RiskPredictionModel,
    m.TitleItemModel,
    m.DocumentUploadModel,
    m.LenderConditionModel,
    m.OrderDocumentModel,
    m.OrderStatusHistoryModel,
    m.TitleRecordModel,
    m.TaxRecordModel,
    m.OrderModel,
    m.ProcessorModel,
    m.CountyModel,
    m.StateModel,
)


def reset_data(session: Session) -> None:
    """Delete all generated data (model versions and audit log are kept)."""
    for model in _TABLES_IN_DELETE_ORDER:
        session.execute(delete(model))


def write_dataset(session: Session, dataset: GeneratedDataset) -> None:
    """Persist a generated dataset in one transaction, parents before children.

    Orders reference counties and processors by key only (no ORM relationship), so each
    level is flushed before the next to respect foreign keys.
    """
    for batch in (
        dataset.states,
        dataset.counties,
        dataset.processors,
        [o.model for o in dataset.orders],
    ):
        session.add_all(batch)
        session.flush()


def summarise(dataset: GeneratedDataset) -> dict[str, object]:
    """Headline numbers for the console and the README."""
    history = [o for o in dataset.orders if o.delayed is not None]
    delayed = [o for o in history if o.delayed]
    return {
        "historical_orders": len(history),
        "open_orders": len(dataset.orders) - len(history),
        "delay_rate": round(len(delayed) / max(1, len(history)), 3),
        "delay_causes": dict(Counter(str(o.cause) for o in delayed)),
    }


def _parse(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate synthetic Clear-to-Close data.")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--history", type=int, default=5000, help="historical (closed) orders")
    parser.add_argument("--open", type=int, default=50, help="open orders for the live queue")
    parser.add_argument(
        "--as-of", default="2026-12-11", help="snapshot date for open orders (YYYY-MM-DD)"
    )
    parser.add_argument("--reset", action="store_true", help="delete existing generated data first")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    args = _parse(argv)
    settings = Settings()
    configure_logging(settings)
    as_of = datetime.combine(date.fromisoformat(args.as_of), time(8, 0), UTC)
    config = GeneratorConfig(
        seed=args.seed, historical_orders=args.history, open_orders=args.open, as_of=as_of
    )
    dataset = SyntheticDataGenerator(config).generate()

    engine = create_db_engine(settings.sqlalchemy_url)
    with Session(engine) as session, session.begin():
        if args.reset:
            reset_data(session)
        write_dataset(session, dataset)
    engine.dispose()
    logger.info("Synthetic data generated", extra=summarise(dataset))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        logging.getLogger(__name__).exception("Command failed")
        raise SystemExit(1) from None
