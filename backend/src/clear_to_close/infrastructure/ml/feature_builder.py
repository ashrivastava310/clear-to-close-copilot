"""Turns a stored order into model features as they were known at a snapshot moment.

Anything with a timestamp after the snapshot counts as not yet known, so training on closed
orders never peeks at the future (no leakage). Labels for training are rebuilt from the same
timestamps: an order was delayed if it closed after its scheduled date, and the cause is the
kind of work that finished last.
"""

from __future__ import annotations

from datetime import UTC, datetime, time, timedelta

from clear_to_close.domain.enums import (
    DelayCause,
    DocumentType,
    LoanPurpose,
    LoanType,
    OrderStatus,
    TitleItemType,
)
from clear_to_close.domain.features import FEATURE_NAMES
from clear_to_close.infrastructure.persistence.models import OrderModel

_LIEN_TYPES = {TitleItemType.LIEN, TitleItemType.JUDGMENT, TitleItemType.TAX_LIEN}
MIN_LEAD_DAYS = 5
LEAD_DAY_SPREAD = 11  # historical snapshots fall 5..15 days before the scheduled close


def _days(later: datetime, earlier: datetime) -> float:
    return max(0.0, (later - earlier).total_seconds() / 86_400)


def _open_at(opened: datetime | None, cleared: datetime | None, at: datetime) -> bool:
    return opened is not None and opened <= at and (cleared is None or cleared > at)


def training_snapshot(order: OrderModel) -> datetime:
    """Deterministic scoring moment for a closed order: 5-15 days before its scheduled close."""
    lead = MIN_LEAD_DAYS + order.id % LEAD_DAY_SPREAD
    return datetime.combine(order.scheduled_close_date - timedelta(days=lead), time(8, 0), UTC)


def build_features(order: OrderModel, at: datetime, county_backlog_days: int) -> dict[str, float]:
    """Feature vector for `order` as it stood at `at`."""
    title, tax = order.title_record, order.tax_record
    commitment = title.commitment_received_at if title else None
    commitment_known = commitment is not None and commitment <= at

    open_title = [t for t in order.title_items if _open_at(t.opened_at, t.cleared_at, at)]
    open_reqs = [t for t in open_title if t.item_type is TitleItemType.REQUIREMENT]
    open_liens = [t for t in open_title if t.item_type in _LIEN_TYPES]
    open_conditions = [c for c in order.conditions if _open_at(c.opened_at, c.cleared_at, at)]
    open_docs = [d for d in order.documents if _open_at(d.requested_at, d.received_at, at)]
    open_doc_types = {d.doc_type for d in open_docs}

    payoff_open = title is not None and _open_at(
        title.payoff_requested_at, title.payoff_received_at, at
    )
    tax_open = tax is not None and _open_at(tax.tax_cert_requested_at, tax.tax_cert_received_at, at)

    history = [s for s in order.status_history if s.entered_at <= at]
    status = history[-1].status if history else OrderStatus.OPENED
    status_since = history[-1].entered_at if history else order.opened_at

    features = {
        "days_to_close": float((order.scheduled_close_date - at.date()).days),
        "order_age_days": _days(at, order.opened_at),
        "loan_amount_k": float(order.loan_amount) / 1000,
        "is_fha": float(order.loan_type is LoanType.FHA),
        "is_va": float(order.loan_type is LoanType.VA),
        "is_usda": float(order.loan_type is LoanType.USDA),
        "is_refinance": float(order.loan_purpose is LoanPurpose.REFINANCE),
        "county_backlog_days": float(county_backlog_days),
        "commitment_received": float(commitment_known),
        "days_since_commitment": _days(at, commitment) if commitment_known and commitment else 0.0,
        "open_title_requirements": float(len(open_reqs)),
        "open_liens_judgments": float(len(open_liens)),
        "oldest_open_title_days": max((_days(at, t.opened_at) for t in open_title), default=0.0),
        "vesting_mismatch": float(bool(title and commitment_known and title.vesting_mismatch)),
        "estate_trust_poa": float(bool(title and commitment_known and title.estate_trust_poa)),
        "payoff_outstanding": float(payoff_open),
        "payoff_wait_days": (
            _days(at, title.payoff_requested_at)
            if payoff_open and title and title.payoff_requested_at
            else 0.0
        ),
        "tax_cert_outstanding": float(tax_open),
        "tax_wait_days": (
            _days(at, tax.tax_cert_requested_at)
            if tax_open and tax and tax.tax_cert_requested_at
            else 0.0
        ),
        "delinquent_taxes": float(bool(tax and tax.delinquent_amount > 0)),
        "taxes_due_before_close": float(bool(tax and tax.taxes_due_before_close)),
        "open_conditions": float(len(open_conditions)),
        "oldest_condition_days": max(
            (_days(at, c.opened_at) for c in open_conditions), default=0.0
        ),
        "documents_outstanding": float(len(open_docs)),
        "hoa_cert_outstanding": float(DocumentType.HOA_CERT in open_doc_types),
        "survey_outstanding": float(DocumentType.SURVEY in open_doc_types),
        "days_in_current_status": _days(at, status_since),
        "in_curative": float(status is OrderStatus.CURATIVE),
        "pending_conditions": float(status is OrderStatus.PENDING_CONDITIONS),
    }
    return {name: features[name] for name in FEATURE_NAMES}


def outcome(order: OrderModel) -> tuple[bool, DelayCause | None]:
    """Training label for a closed order: (delayed, cause of the delay)."""
    if order.actual_close_date is None:
        raise ValueError(f"{order.order_number} is still open; it has no outcome yet.")
    delayed = order.actual_close_date > order.scheduled_close_date
    if not delayed:
        return False, None
    finish: list[tuple[datetime, DelayCause]] = []
    title, tax = order.title_record, order.tax_record
    finish += [(t.cleared_at, DelayCause.TITLE) for t in order.title_items if t.cleared_at]
    if title and title.payoff_received_at:
        finish.append((title.payoff_received_at, DelayCause.TITLE))
    if tax and tax.tax_cert_received_at:
        finish.append((tax.tax_cert_received_at, DelayCause.TAXES))
    finish += [(c.cleared_at, DelayCause.CONDITIONS) for c in order.conditions if c.cleared_at]
    finish += [(d.received_at, DelayCause.DOCUMENTS) for d in order.documents if d.received_at]
    cause = max(finish, key=lambda pair: pair[0])[1] if finish else DelayCause.CONDITIONS
    return True, cause
