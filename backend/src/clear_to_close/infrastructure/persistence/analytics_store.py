"""Read-only aggregates for the Insights page (Phase 6): closed-order history and model quality."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from typing import Any

from sqlalchemy import Row, case, func, select, true
from sqlalchemy.orm import Session, selectinload, sessionmaker

from clear_to_close.application.dto import (
    CalibrationBin,
    DelayHistory,
    DriverShare,
    ModelQuality,
    RateRow,
)
from clear_to_close.domain.enums import DelayCause
from clear_to_close.domain.features import FEATURES
from clear_to_close.infrastructure.ml.feature_builder import outcome
from clear_to_close.infrastructure.ml.training import CAUSE_MODEL, DELAY_MODEL
from clear_to_close.infrastructure.persistence.models import (
    CountyModel,
    ModelVersionModel,
    OrderModel,
    ProcessorModel,
)

MIN_COUNTY_ORDERS = 25
TOP_COUNTIES = 8

_IS_DELAYED = case((OrderModel.actual_close_date > OrderModel.scheduled_close_date, 1), else_=0)
_CLOSED = OrderModel.actual_close_date.is_not(None)


def _rows(rows: Sequence[Row[Any]]) -> tuple[RateRow, ...]:
    return tuple(RateRow(str(label), int(n), int(d or 0)) for label, n, d in rows)


def _float(metrics: dict[str, Any], key: str) -> float | None:
    value = metrics.get(key)
    return float(value) if isinstance(value, int | float) else None


class SqlAlchemyAnalyticsStore:
    """Aggregates computed in SQL where possible; delay causes need each order's work items."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sessions = session_factory

    def delay_history(self) -> DelayHistory:
        """Delay rates by loan type, county and processor, and the causes of delays."""
        count, delayed = func.count(OrderModel.id), func.sum(_IS_DELAYED)
        with self._sessions() as session:
            total, late = session.execute(select(count, delayed).where(_CLOSED)).one()
            by_loan = session.execute(
                select(OrderModel.loan_type, count, delayed)
                .where(_CLOSED)
                .group_by(OrderModel.loan_type)
                .order_by(OrderModel.loan_type)
            ).all()
            county_label = CountyModel.name + ", " + CountyModel.state_code
            by_county = session.execute(
                select(county_label, count, delayed)
                .join(CountyModel, CountyModel.id == OrderModel.county_id)
                .where(_CLOSED)
                .group_by(CountyModel.name, CountyModel.state_code)
                .having(count >= MIN_COUNTY_ORDERS)
            ).all()
            by_processor = session.execute(
                select(ProcessorModel.display_name, count, delayed)
                .join(ProcessorModel, ProcessorModel.id == OrderModel.processor_id)
                .where(_CLOSED)
                .group_by(ProcessorModel.display_name)
                .order_by(ProcessorModel.display_name)
            ).all()
            causes = self._causes(session)
        counties = sorted(_rows(by_county), key=lambda r: (-r.delay_rate, -r.orders))
        return DelayHistory(
            closed_orders=int(total or 0),
            delayed_orders=int(late or 0),
            causes=tuple(causes.most_common()),
            by_loan_type=_rows(by_loan),
            by_county=tuple(counties[:TOP_COUNTIES]),
            by_processor=_rows(by_processor),
        )

    @staticmethod
    def _causes(session: Session) -> Counter[DelayCause]:
        late = session.scalars(
            select(OrderModel)
            .options(
                selectinload(OrderModel.title_record),
                selectinload(OrderModel.tax_record),
                selectinload(OrderModel.title_items),
                selectinload(OrderModel.conditions),
                selectinload(OrderModel.documents),
            )
            .where(_CLOSED, OrderModel.actual_close_date > OrderModel.scheduled_close_date)
        )
        counts: Counter[DelayCause] = Counter()
        for order in late:
            _, cause = outcome(order)
            if cause is not None:
                counts[cause] += 1
        return counts

    def model_quality(self) -> ModelQuality | None:
        """Held-out metrics stored when the active models were trained."""
        with self._sessions() as session:
            active = {
                m.model_name: m
                for m in session.scalars(
                    select(ModelVersionModel).where(ModelVersionModel.is_active == true())
                )
            }
        delay = active.get(DELAY_MODEL)
        if delay is None:
            return None
        m = delay.metrics_json
        cause = active[CAUSE_MODEL].metrics_json if CAUSE_MODEL in active else {}
        rows = int(m.get("rows", 0))
        return ModelQuality(
            version=delay.version,
            trained_at=delay.trained_at,
            training_orders=rows,
            test_orders=int(m.get("test_rows", round(rows * 0.2))),
            auc=float(m["test_auc"]),
            precision_top_20pct=float(m["test_precision_top_20pct"]),
            brier=float(m["test_brier"]),
            base_delay_rate=float(m["delay_rate"]),
            cause_accuracy=_float(cause, "test_accuracy"),
            cause_baseline=_float(cause, "majority_baseline"),
            calibration=tuple(
                CalibrationBin(
                    float(b["low"]),
                    float(b["high"]),
                    int(b["orders"]),
                    float(b["predicted"]),
                    float(b["actual"]),
                )
                for b in m.get("calibration", [])
            ),
            drivers=tuple(
                DriverShare(
                    str(d["feature"]),
                    FEATURES[d["feature"]].label if d["feature"] in FEATURES else d["feature"],
                    float(d["share"]),
                )
                for d in m.get("drivers", [])
            ),
        )
