"""Synthetic mortgage-order generator (ADR-0005: synthetic data only).

How realism is achieved without leaking the answer:

1. Each order gets hidden factors (title complexity, borrower responsiveness, lender strictness,
   county backlog). They are never stored.
2. Every work item (title requirement, payoff, tax certificate, lender condition, document) gets
   an open time and a resolution time drawn from those factors **plus random noise**.
3. The order is ready when its last item clears. It is *delayed* when it is not ready a day
   before the scheduled close; the *cause* is the category of the item that cleared last.

The model later sees only what was observable at a snapshot before closing (which items were
still open and for how long), so it must learn patterns rather than copy a formula.
Open orders are cut off at ``as_of``: nothing that happens after it is stored.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal

from clear_to_close.domain.enums import (
    DataSource,
    DelayCause,
    DocumentType,
    ItemStatus,
    LoanPurpose,
    LoanType,
    OrderStatus,
    TitleItemType,
)
from clear_to_close.infrastructure.persistence.models import (
    CountyModel,
    LenderConditionModel,
    OrderDocumentModel,
    OrderModel,
    OrderStatusHistoryModel,
    ProcessorModel,
    StateModel,
    TaxRecordModel,
    TitleItemModel,
    TitleRecordModel,
)
from clear_to_close.infrastructure.synthetic import reference as ref

DAY = timedelta(days=1)
_LOAN_TYPES = (
    (LoanType.CONVENTIONAL, 0.60),
    (LoanType.FHA, 0.22),
    (LoanType.VA, 0.12),
    (LoanType.USDA, 0.06),
)
# Simulation parameters (probabilities and thresholds), named for readability.
P_PURCHASE = 0.65
P_SELLER_LOAN = 0.80
P_TAX_LIEN = 0.03
P_DELINQUENT = 0.08
P_TAXES_DUE = 0.15
LONG_SLIP_DAYS = 5
_DOC_SPECS = (
    (DocumentType.BORROWER_ID, 1.0, 2.0),
    (DocumentType.INSURANCE, 1.0, 4.0),
    (DocumentType.HOA_CERT, 0.40, 7.0),
    (DocumentType.SURVEY, 0.30, 8.0),
)
_STRICTNESS = {
    LoanType.CONVENTIONAL: 1.0,
    LoanType.FHA: 1.35,
    LoanType.VA: 1.25,
    LoanType.USDA: 1.4,
}


@dataclass(frozen=True, slots=True)
class GeneratorConfig:
    """Size and timing of the generated dataset."""

    seed: int = 42
    historical_orders: int = 5000
    open_orders: int = 50
    as_of: datetime = datetime(2026, 12, 11, 8, 0, tzinfo=UTC)
    history_days: int = 420
    pace: float = 1.5  # multiplies every work duration; tuned so about a quarter of orders slip


@dataclass(frozen=True, slots=True)
class _Profile:
    """Hidden per-order factors. Used only inside the generator; never persisted."""

    opened: datetime
    title_cx: float  # 0..1, how complicated the title is
    slowness: float  # 0.6..1.6, inverse of borrower and party responsiveness
    strict: float  # lender programme strictness
    backlog: int  # county recording backlog, days


@dataclass(slots=True)
class _Item:
    """One unit of work that must clear before closing."""

    cause: DelayCause
    opened: datetime
    cleared: datetime


@dataclass(slots=True)
class GeneratedOrder:
    """An order plus generator-only facts used by tests and reports (not persisted)."""

    model: OrderModel
    delayed: bool | None
    cause: DelayCause | None
    items: list[_Item] = field(default_factory=list)


@dataclass(slots=True)
class GeneratedDataset:
    """Everything the generator produced, ready to be added to a session."""

    states: list[StateModel]
    counties: list[CountyModel]
    processors: list[ProcessorModel]
    orders: list[GeneratedOrder]


class SyntheticDataGenerator:
    """Deterministic for a given config: the same seed always produces the same data."""

    def __init__(self, config: GeneratorConfig | None = None) -> None:
        self._cfg = config or GeneratorConfig()
        self._rng = random.Random(self._cfg.seed)

    # ------------------------------------------------------------------ public
    def generate(self) -> GeneratedDataset:
        """Build reference data, historical orders and open orders."""
        states, counties, backlog = self._reference_data()
        processors = [ProcessorModel(display_name=n, team=t) for n, t in ref.PROCESSORS]
        for i, p in enumerate(processors, start=1):
            p.id = i
        orders: list[GeneratedOrder] = []
        total = self._cfg.historical_orders + self._cfg.open_orders
        for index in range(total):
            is_open = index >= self._cfg.historical_orders
            county = self._rng.choice(counties)
            orders.append(
                self._order(
                    number=index + 1,
                    county=county,
                    county_backlog=backlog[county.id],
                    processor_id=self._rng.randint(1, len(processors)),
                    is_open=is_open,
                )
            )
        return GeneratedDataset(states, counties, processors, orders)

    # ------------------------------------------------------------------ reference
    def _reference_data(self) -> tuple[list[StateModel], list[CountyModel], dict[int, int]]:
        states: list[StateModel] = []
        counties: list[CountyModel] = []
        backlog: dict[int, int] = {}
        self._city: dict[int, str] = {}
        county_id = 0
        for code, name, county_list in ref.STATES:
            states.append(StateModel(code=code, name=name))
            for county_name, city, days in county_list:
                county_id += 1
                counties.append(
                    CountyModel(
                        id=county_id, state_code=code, name=county_name, recording_backlog_days=days
                    )
                )
                backlog[county_id] = days
                self._city[county_id] = f"{city} {code}"
        return states, counties, backlog

    # ------------------------------------------------------------------ helpers
    def _days(self, median_days: float, spread: float = 0.6) -> timedelta:
        """Log-normal duration: most items are quick, a few take much longer."""
        return timedelta(days=self._cfg.pace * median_days * math.exp(self._rng.gauss(0.0, spread)))

    def _poisson(self, lam: float) -> int:
        limit, k, p = math.exp(-lam), 0, 1.0
        while True:
            p *= self._rng.random()
            if p <= limit:
                return k
            k += 1

    def _pick_loan_type(self) -> LoanType:
        roll, acc = self._rng.random(), 0.0
        for loan_type, weight in _LOAN_TYPES:
            acc += weight
            if roll <= acc:
                return loan_type
        return LoanType.CONVENTIONAL

    def _address(self) -> str:
        number = self._rng.randint(2, 1999)
        return f"{number} {self._rng.choice(ref.STREET_NAMES)} {self._rng.choice(ref.STREET_TYPES)}"

    # ------------------------------------------------------------------ order
    def _order(
        self,
        *,
        number: int,
        county: CountyModel,
        county_backlog: int,
        processor_id: int,
        is_open: bool,
    ) -> GeneratedOrder:
        rng, as_of = self._rng, self._cfg.as_of
        loan_type = self._pick_loan_type()
        purpose = LoanPurpose.PURCHASE if rng.random() < P_PURCHASE else LoanPurpose.REFINANCE
        if is_open:
            scheduled = as_of.date() + timedelta(days=rng.randint(1, 14))
        else:
            scheduled = as_of.date() - timedelta(days=rng.randint(3, self._cfg.history_days))
        opened = datetime.combine(scheduled - timedelta(days=rng.randint(30, 45)), time(14, 0), UTC)
        opened += timedelta(minutes=rng.randint(-300, 180))
        # Hidden factors: drive durations, never stored.
        p = _Profile(
            opened=opened,
            title_cx=rng.betavariate(2.0, 5.0),
            slowness=1.6 - rng.betavariate(5.0, 2.0),
            strict=_STRICTNESS[loan_type],
            backlog=county_backlog,
        )

        items: list[_Item] = []
        title_record, title_items = self._title_work(p, purpose, items)
        tax_record = self._taxes(p, scheduled, items)
        conditions = self._conditions(p, items)
        documents = self._documents(p, items)

        # Outcome: ready when the last item clears, plus a day to prepare the closing package.
        last = max(items, key=lambda it: it.cleared)
        ready_at = last.cleared + DAY
        delayed = ready_at.date() > scheduled - DAY
        actual_close = ready_at.date() + timedelta(days=rng.randint(1, 3)) if delayed else scheduled
        slip_days = (actual_close - scheduled).days
        order = OrderModel(
            id=number,
            order_number=f"CTC-{number:05d}",
            county_id=county.id,
            processor_id=processor_id,
            loan_type=loan_type,
            loan_purpose=purpose,
            loan_amount=Decimal(
                max(80_000, min(1_500_000, round(rng.lognormvariate(12.65, 0.42), -3)))
            ),
            opened_at=opened,
            scheduled_close_date=scheduled,
            actual_close_date=None if is_open else actual_close,
            reschedule_count=0 if is_open or not delayed else 1 + int(slip_days > LONG_SLIP_DAYS),
            current_status=OrderStatus.OPENED,
            property_address=f"{self._address()}, {self._city[county.id]}",
            is_synthetic=True,
        )
        order.title_record = title_record
        order.tax_record = tax_record
        order.title_items = title_items
        order.conditions = conditions
        order.documents = documents
        order.status_history = [
            OrderStatusHistoryModel(status=s, entered_at=t)
            for s, t in self._status_history(p, title_record, items, ready_at, actual_close)
        ]
        cause: DelayCause | None = last.cause if delayed else None
        outcome: bool | None = delayed
        if is_open:
            self._cut_off_at(order, as_of)
            outcome, cause = None, None
        order.current_status = (
            order.status_history[-1].status if order.status_history else OrderStatus.OPENED
        )
        return GeneratedOrder(order, outcome, cause, items)

    def _title_work(
        self, p: _Profile, purpose: LoanPurpose, items: list[_Item]
    ) -> tuple[TitleRecordModel, list[TitleItemModel]]:
        """Commitment, curative requirements, liens and the payoff statement."""
        rng = self._rng
        commitment_at = p.opened + self._days(3.0 * (0.7 + p.backlog / 6))
        vesting_mismatch = rng.random() < 0.04 + 0.30 * p.title_cx
        estate = rng.random() < 0.02 + 0.10 * p.title_cx
        specs: list[tuple[TitleItemType, str, float]] = [
            (TitleItemType.REQUIREMENT, rng.choice(ref.TITLE_REQUIREMENT_TEXT), 5.0)
            for _ in range(self._poisson(0.6 + 3.2 * p.title_cx))
        ]
        optional = (
            (
                vesting_mismatch,
                TitleItemType.REQUIREMENT,
                "Name affidavit for vesting mismatch",
                8.0,
            ),
            (estate, TitleItemType.REQUIREMENT, "Probate letters of administration", 16.0),
            (
                rng.random() < 0.05 + 0.25 * p.title_cx,
                TitleItemType.LIEN,
                "Unreleased prior mortgage on record",
                10.0,
            ),
            (
                rng.random() < 0.02 + 0.12 * p.title_cx,
                TitleItemType.JUDGMENT,
                "Abstract of judgment against a seller",
                14.0,
            ),
            (
                rng.random() < P_TAX_LIEN,
                TitleItemType.TAX_LIEN,
                "State tax lien against a seller",
                12.0,
            ),
        )
        specs += [(kind, text, median) for present, kind, text, median in optional if present]
        title_items = []
        for item_type, text, median in specs:
            cleared = commitment_at + self._days(median * p.slowness * (0.8 + p.title_cx))
            items.append(_Item(DelayCause.TITLE, commitment_at, cleared))
            title_items.append(
                TitleItemModel(
                    item_type=item_type,
                    description=text,
                    source=DataSource.GENERATED,
                    opened_at=commitment_at,
                    cleared_at=cleared,
                    status=ItemStatus.CLEARED,
                )
            )
        # Refinances always need a payoff; most purchases have a seller loan to pay off.
        payoff_req = payoff_rcv = None
        if purpose is LoanPurpose.REFINANCE or rng.random() < P_SELLER_LOAN:
            payoff_req = p.opened + timedelta(days=rng.uniform(3, 12))
            payoff_rcv = payoff_req + self._days(4.0 * p.slowness)
            items.append(_Item(DelayCause.TITLE, payoff_req, payoff_rcv))
        record = TitleRecordModel(
            commitment_received_at=commitment_at,
            vesting_mismatch=vesting_mismatch,
            estate_trust_poa=estate,
            payoff_requested_at=payoff_req,
            payoff_received_at=payoff_rcv,
        )
        return record, title_items

    def _taxes(self, p: _Profile, scheduled: date, items: list[_Item]) -> TaxRecordModel:
        """Tax certificate; delinquent taxes make it slower."""
        rng = self._rng
        delinquent = rng.random() < P_DELINQUENT
        requested = p.opened + timedelta(days=rng.uniform(2, 7))
        received = requested + self._days(
            3.5 * (0.7 + p.backlog / 5) * (1.8 if delinquent else 1.0)
        )
        items.append(_Item(DelayCause.TAXES, requested, received))
        next_month = (scheduled.replace(day=1) + timedelta(days=32)).replace(day=1)
        return TaxRecordModel(
            tax_cert_requested_at=requested,
            tax_cert_received_at=received,
            delinquent_amount=Decimal(rng.randint(400, 6000)) if delinquent else Decimal("0.00"),
            taxes_due_before_close=rng.random() < P_TAXES_DUE,
            next_due_date=next_month,
        )

    def _conditions(self, p: _Profile, items: list[_Item]) -> list[LenderConditionModel]:
        """Underwriting conditions; stricter loan programmes have more and slower ones."""
        rng = self._rng
        conditions = []
        for _ in range(self._poisson(1.2 + 1.8 * p.strict)):
            c_type, c_text = rng.choice(ref.CONDITION_TYPES)
            opened = p.opened + timedelta(days=rng.uniform(2, 20))
            cleared = opened + self._days(4.5 * p.strict * p.slowness)
            items.append(_Item(DelayCause.CONDITIONS, opened, cleared))
            conditions.append(
                LenderConditionModel(
                    condition_type=c_type, description=c_text, opened_at=opened, cleared_at=cleared
                )
            )
        return conditions

    def _documents(self, p: _Profile, items: list[_Item]) -> list[OrderDocumentModel]:
        """Closing documents: ID and insurance always; HOA certificate and survey sometimes."""
        rng = self._rng
        documents = []
        for doc_type, probability, median in _DOC_SPECS:
            if rng.random() >= probability:
                continue
            requested = p.opened + timedelta(days=rng.uniform(2, 18))
            received = requested + self._days(median * p.slowness)
            items.append(_Item(DelayCause.DOCUMENTS, requested, received))
            documents.append(
                OrderDocumentModel(doc_type=doc_type, requested_at=requested, received_at=received)
            )
        return documents

    @staticmethod
    def _status_history(
        p: _Profile,
        title: TitleRecordModel,
        items: list[_Item],
        ready_at: datetime,
        actual_close: date,
    ) -> list[tuple[OrderStatus, datetime]]:
        opened = p.opened
        commitment_at = title.commitment_received_at or opened
        title_work = [
            it for it in items if it.cause is DelayCause.TITLE and it.opened == commitment_at
        ]
        history = [
            (OrderStatus.OPENED, opened),
            (OrderStatus.TITLE_SEARCH, opened + timedelta(hours=6)),
            (OrderStatus.COMMITMENT_ISSUED, commitment_at),
        ]
        title_done = max((it.cleared for it in title_work), default=commitment_at)
        if title_work:
            history.append((OrderStatus.CURATIVE, commitment_at + timedelta(hours=2)))
        open_after_title = [
            it for it in items if it.cause is not DelayCause.TITLE and it.cleared > title_done
        ]
        if open_after_title:
            history.append((OrderStatus.PENDING_CONDITIONS, title_done + timedelta(hours=1)))
        history.append((OrderStatus.CLEAR_TO_CLOSE, ready_at))
        history.append((OrderStatus.CLOSED, datetime.combine(actual_close, time(17, 0), UTC)))
        return sorted(history, key=lambda pair: pair[1])

    @staticmethod
    def _cut_off_at(order: OrderModel, as_of: datetime) -> None:
        """Remove everything an open order could not know yet."""

        def known(ts: datetime | None) -> datetime | None:
            return ts if ts is not None and ts <= as_of else None

        title = order.title_record
        assert title is not None  # noqa: S101 - set just above
        title.commitment_received_at = known(title.commitment_received_at)
        title.payoff_requested_at = known(title.payoff_requested_at)
        title.payoff_received_at = (
            known(title.payoff_received_at) if title.payoff_requested_at else None
        )
        if title.commitment_received_at is None:
            title.vesting_mismatch = False
            title.estate_trust_poa = False
        tax = order.tax_record
        assert tax is not None  # noqa: S101
        tax.tax_cert_requested_at = known(tax.tax_cert_requested_at)
        tax.tax_cert_received_at = (
            known(tax.tax_cert_received_at) if tax.tax_cert_requested_at else None
        )

        order.title_items = [t for t in order.title_items if t.opened_at <= as_of]
        for t in order.title_items:
            t.cleared_at = known(t.cleared_at)
            t.status = ItemStatus.CLEARED if t.cleared_at else ItemStatus.OPEN
        order.conditions = [c for c in order.conditions if c.opened_at <= as_of]
        for c in order.conditions:
            c.cleared_at = known(c.cleared_at)
        order.documents = [d for d in order.documents if d.requested_at <= as_of]
        for d in order.documents:
            d.received_at = known(d.received_at)
        order.status_history = [s for s in order.status_history if s.entered_at <= as_of]
