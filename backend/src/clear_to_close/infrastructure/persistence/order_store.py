"""SQLAlchemy implementation of the OrderStore port (works on SQL Server and SQLite)."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import func, select, true
from sqlalchemy.orm import Session, selectinload, sessionmaker

from clear_to_close.application.dto import OrderDossier, QueueItem, TimelineEntry, WorkItem
from clear_to_close.domain.enums import DelayCause
from clear_to_close.domain.features import RESOLUTION_FOR_FEATURE, OrderFeatures
from clear_to_close.domain.risk import RiskTier
from clear_to_close.domain.scoring import RiskAssessment, RiskFactor
from clear_to_close.infrastructure.ml.feature_builder import build_features
from clear_to_close.infrastructure.ml.training import county_backlogs, load_orders
from clear_to_close.infrastructure.persistence.models import (
    ModelVersionModel,
    OrderModel,
    PredictionFactorModel,
    ProcessorModel,
    RiskPredictionModel,
)

_DOC_LABEL = {
    "PAYOFF": "Payoff statement",
    "HOA_CERT": "HOA certificate",
    "SURVEY": "Survey",
    "BORROWER_ID": "Borrower identification",
    "INSURANCE": "Homeowners insurance binder",
    "TITLE_COMMITMENT": "Title commitment",
    "OTHER": "Other document",
}


def _known(ts: datetime | None, as_of: datetime) -> datetime | None:
    return ts if ts is not None and ts <= as_of else None


class SqlAlchemyOrderStore:
    """Reads orders and predictions; writes scoring runs."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sessions = session_factory

    # ------------------------------------------------------------------ features
    def open_order_features(self, as_of: datetime) -> list[tuple[int, OrderFeatures]]:
        """Features of every open order."""
        with self._sessions() as session:
            backlog = county_backlogs(session)
            return [
                (o.id, build_features(o, as_of, backlog[o.county_id]))
                for o in load_orders(session, closed=False)
            ]

    def order_features(self, order_number: str, as_of: datetime) -> OrderFeatures | None:
        """Features of one open order."""
        with self._sessions() as session:
            order = self._load_order(session, order_number)
            if order is None or order.actual_close_date is not None:
                return None
            return build_features(order, as_of, county_backlogs(session)[order.county_id])

    # ------------------------------------------------------------------ writes
    def save_assessments(
        self, scored: Sequence[tuple[int, RiskAssessment]], scored_at: datetime
    ) -> None:
        """Insert one prediction (with its factors) per order."""
        with self._sessions.begin() as session:
            versions = {
                v.model_name: v.id
                for v in session.scalars(
                    select(ModelVersionModel).where(ModelVersionModel.is_active == true())
                )
            }
            delay_version = versions["delay"]
            for order_id, a in scored:
                prediction = RiskPredictionModel(
                    order_id=order_id,
                    model_version_id=delay_version,
                    scored_at=scored_at,
                    delay_probability=a.probability.value,
                    risk_tier=a.tier(),
                    predicted_cause=a.cause,
                    cause_confidence=a.cause_confidence,
                )
                prediction.factors = [
                    PredictionFactorModel(
                        rank=rank,
                        feature_name=f.feature[:64],
                        feature_value=f"{f.value:g}"[:64],
                        contribution=round(f.points, 3),
                        description=f.description[:255],
                    )
                    for rank, f in enumerate(a.factors, start=1)
                ]
                session.add(prediction)

    # ------------------------------------------------------------------ reads
    def _latest_predictions(
        self, session: Session, order_ids: Sequence[int]
    ) -> dict[int, RiskPredictionModel]:
        if not order_ids:
            return {}
        latest_ids = (
            select(func.max(RiskPredictionModel.id))
            .where(RiskPredictionModel.order_id.in_(order_ids))
            .group_by(RiskPredictionModel.order_id)
        )
        rows = session.scalars(
            select(RiskPredictionModel)
            .where(RiskPredictionModel.id.in_(latest_ids))
            .options(selectinload(RiskPredictionModel.factors))
        )
        return {p.order_id: p for p in rows}

    @staticmethod
    def _top_reason(prediction: RiskPredictionModel) -> str:
        """Biggest actionable open issue; otherwise the biggest factor that adds risk."""
        adding = [
            f for f in prediction.factors if f.contribution > 0 and f.feature_name != "_other"
        ]
        for factor in adding:
            if factor.feature_name in RESOLUTION_FOR_FEATURE and float(factor.feature_value) > 0:
                return factor.description
        return adding[0].description if adding else "No major risk factors"

    def _item(
        self, order: OrderModel, prediction: RiskPredictionModel, processor: str, as_of: datetime
    ) -> QueueItem:
        return QueueItem(
            order_number=order.order_number,
            property_address=order.property_address,
            loan_type=order.loan_type.value,
            loan_purpose=order.loan_purpose.value,
            loan_amount=order.loan_amount,
            processor=processor,
            scheduled_close=order.scheduled_close_date,
            days_to_close=(order.scheduled_close_date - as_of.date()).days,
            current_status=order.current_status.value,
            probability=prediction.delay_probability,
            tier=RiskTier(prediction.risk_tier),
            cause=DelayCause(prediction.predicted_cause),
            cause_confidence=prediction.cause_confidence,
            top_reason=self._top_reason(prediction),
        )

    def _processors(self, session: Session) -> dict[int, str]:
        return {p.id: p.display_name for p in session.scalars(select(ProcessorModel))}

    def risk_queue(self, as_of: datetime) -> list[QueueItem]:
        """Latest prediction for every open, scored order."""
        with self._sessions() as session:
            orders = list(
                session.scalars(select(OrderModel).where(OrderModel.actual_close_date.is_(None)))
            )
            latest = self._latest_predictions(session, [o.id for o in orders])
            names = self._processors(session)
            return [
                self._item(o, latest[o.id], names.get(o.processor_id, ""), as_of)
                for o in orders
                if o.id in latest
            ]

    @staticmethod
    def _load_order(session: Session, order_number: str) -> OrderModel | None:
        return session.scalars(
            select(OrderModel)
            .where(OrderModel.order_number == order_number)
            .options(
                selectinload(OrderModel.title_record),
                selectinload(OrderModel.tax_record),
                selectinload(OrderModel.title_items),
                selectinload(OrderModel.conditions),
                selectinload(OrderModel.documents),
                selectinload(OrderModel.status_history),
            )
        ).first()

    @staticmethod
    def _work_items(order: OrderModel, as_of: datetime) -> tuple[WorkItem, ...]:
        items: list[WorkItem] = [
            WorkItem(DelayCause.TITLE, t.description, t.opened_at, _known(t.cleared_at, as_of))
            for t in order.title_items
            if t.opened_at <= as_of
        ]
        title, tax = order.title_record, order.tax_record
        if title and title.payoff_requested_at and title.payoff_requested_at <= as_of:
            items.append(
                WorkItem(
                    DelayCause.TITLE,
                    "Payoff statement",
                    title.payoff_requested_at,
                    _known(title.payoff_received_at, as_of),
                )
            )
        if tax and tax.tax_cert_requested_at and tax.tax_cert_requested_at <= as_of:
            items.append(
                WorkItem(
                    DelayCause.TAXES,
                    "Tax certificate",
                    tax.tax_cert_requested_at,
                    _known(tax.tax_cert_received_at, as_of),
                )
            )
        items += [
            WorkItem(DelayCause.CONDITIONS, c.description, c.opened_at, _known(c.cleared_at, as_of))
            for c in order.conditions
            if c.opened_at <= as_of
        ]
        items += [
            WorkItem(
                DelayCause.DOCUMENTS,
                _DOC_LABEL.get(d.doc_type.value, d.doc_type.value),
                d.requested_at,
                _known(d.received_at, as_of),
            )
            for d in order.documents
            if d.requested_at <= as_of
        ]
        return tuple(sorted(items, key=lambda w: (not w.is_open, w.opened_at)))

    def dossier(self, order_number: str, as_of: datetime) -> OrderDossier | None:
        """Everything about one scored order."""
        with self._sessions() as session:
            order = self._load_order(session, order_number)
            if order is None:
                return None
            prediction = self._latest_predictions(session, [order.id]).get(order.id)
            if prediction is None:
                return None
            processor = self._processors(session).get(order.processor_id, "")
            version = session.get(ModelVersionModel, prediction.model_version_id)
            factors = tuple(
                RiskFactor(
                    feature=f.feature_name,
                    value=float(f.feature_value) if f.feature_name != "_other" else 0.0,
                    description=f.description,
                    points=f.contribution,
                    resolution=RESOLUTION_FOR_FEATURE.get(f.feature_name),
                )
                for f in prediction.factors
            )
            base = prediction.delay_probability - sum(f.points for f in factors) / 100
            return OrderDossier(
                summary=self._item(order, prediction, processor, as_of),
                opened_at=order.opened_at,
                base_rate=max(0.0, base),
                factors=factors,
                timeline=tuple(
                    TimelineEntry(s.status.value, s.entered_at)
                    for s in order.status_history
                    if s.entered_at <= as_of
                ),
                work_items=self._work_items(order, as_of),
                recommendations=(),
                model_version=version.version if version else "",
                scored_at=prediction.scored_at,
            )

    def latest_scoring(self) -> tuple[str, datetime] | None:
        """Version and time of the newest prediction."""
        with self._sessions() as session:
            row = session.execute(
                select(ModelVersionModel.version, RiskPredictionModel.scored_at)
                .join(
                    ModelVersionModel, ModelVersionModel.id == RiskPredictionModel.model_version_id
                )
                .order_by(RiskPredictionModel.id.desc())
                .limit(1)
            ).first()
            return (row[0], row[1]) if row else None
