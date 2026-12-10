"""Offline engine (ADR-0010): rules and templates, no network, deterministic.

It is the default engine and the fallback when an LLM provider fails, so the product (and the
demo) always works. It handles the synthetic commitment layout and common questions well; an
LLM handles free-form text and phrasing better.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

from clear_to_close.application.dto import (
    Briefing,
    CopilotAnswer,
    DraftRequest,
    EmailDraft,
    ExtractedTitleItem,
    QueueItem,
    TitleReading,
)
from clear_to_close.domain.enums import DelayCause, TitleItemType
from clear_to_close.domain.risk import RiskTier

OFFLINE_ENGINE = "offline"
MAX_DESCRIPTION = 500
_SATURDAY = 5

# ------------------------------------------------------------------ title commitment reader

_ITEM_START = re.compile(r"^\s*(\d{1,3})[.)]\s+(\S.*)$")
_AMOUNT = re.compile(r"\$\s?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?|\d+(?:\.\d{2})?)")
_BOILERPLATE = ("pay the agreed amount", "pay the premiums")


def _section(line: str) -> str | None:
    upper = line.upper()
    if "PART II" in upper or upper.strip().startswith("EXCEPTIONS"):
        return "exceptions"
    if "PART I" in upper or upper.strip().startswith("REQUIREMENTS"):
        return "requirements"
    return None


def classify_title_item(text: str, section: str) -> TitleItemType:
    """Item type from its wording and the schedule it appears in."""
    lower = text.lower()
    if section == "exceptions":
        return TitleItemType.EXCEPTION
    if "judgment" in lower:
        return TitleItemType.JUDGMENT
    if "tax lien" in lower:
        return TitleItemType.TAX_LIEN
    if "mechanic" in lower or "unreleased" in lower or "lis pendens" in lower:
        return TitleItemType.LIEN
    return TitleItemType.REQUIREMENT


def _amount(text: str) -> Decimal | None:
    match = _AMOUNT.search(text)
    if not match:
        return None
    try:
        return Decimal(match.group(1).replace(",", ""))
    except InvalidOperation:
        return None


class OfflineTitleReader:
    """Reads numbered Schedule B-I and B-II items from commitment text."""

    engine = OFFLINE_ENGINE

    def read(self, text: str) -> TitleReading:
        """Items found in the text; standard boilerplate requirements are skipped."""
        found: list[tuple[str, str]] = []
        section: str | None = None
        saw_section = False
        current: list[str] | None = None

        def flush() -> None:
            nonlocal current
            if current is not None:
                found.append((section or "requirements", " ".join(current)))
            current = None

        for line in text.splitlines():
            is_caps = line.strip().isupper()
            heading = _section(line) if "SCHEDULE" in line.upper() or is_caps else None
            if heading:
                flush()
                section, saw_section = heading, True
                continue
            if is_caps and not _ITEM_START.match(line):
                # Banners and titles end the current item (PDF text often has no blank lines).
                flush()
                continue
            match = _ITEM_START.match(line)
            if match and (section or not saw_section):
                flush()
                current = [match.group(2).strip()]
            elif current is not None and line.strip():
                current.append(line.strip())
            else:
                flush()
        flush()

        items: list[ExtractedTitleItem] = []
        for where, raw in found:
            description = " ".join(raw.split())[:MAX_DESCRIPTION]
            if not description or description.lower().startswith(_BOILERPLATE):
                continue
            items.append(
                ExtractedTitleItem(
                    item_type=classify_title_item(description, where),
                    description=description,
                    amount=_amount(description),
                )
            )
        return TitleReading(items=tuple(items), engine=self.engine)


# ------------------------------------------------------------------ email drafter


@dataclass(frozen=True, slots=True)
class _Template:
    recipient: str
    greeting: str
    ask: str


_TEMPLATES: dict[str, _Template] = {
    "payoff": _Template(
        "Payoff department, current lender",
        "Hello",
        "Could you send a payoff statement good through the closing date, with the per-diem "
        "and wiring instructions?",
    ),
    "vesting": _Template(
        "Title examiner",
        "Hi",
        "The names on the vesting deed and the borrower's documents do not match. Could you "
        "confirm what you need (a name affidavit or a corrective deed) to clear this?",
    ),
    "title_requirements": _Template(
        "Title examiner",
        "Hi",
        "Could you confirm the status of the open Schedule B-I requirements and tell me what "
        "is still needed from our side to clear them?",
    ),
    "liens": _Template(
        "Title examiner",
        "Hi",
        "There are open liens or judgments on title. Could you confirm the payoff amounts and "
        "how the releases will be recorded before closing?",
    ),
    "tax_cert": _Template(
        "County tax office",
        "Hello",
        "Could you provide a current tax certificate for the property, including any "
        "delinquent amount and the next due date?",
    ),
    "conditions": _Template(
        "Loan officer",
        "Hi",
        "The underwriting conditions below are still open. Could you help collect the items "
        "from the borrower and confirm when they will be cleared?",
    ),
    "documents": _Template(
        "Loan officer",
        "Hi",
        "We are still missing some closing documents. Could you help us collect them?",
    ),
}


def _long_date(day: date) -> str:
    return f"{day:%A}, {day:%B} {day.day}"


def _deadline(close: date, days_to_close: int) -> str:
    if days_to_close <= 2:  # noqa: PLR2004 - two days is the follow-up cut-off
        return "end of day today"
    due = close - timedelta(days=2)
    while due.weekday() >= _SATURDAY:
        due -= timedelta(days=1)
    return _long_date(due)


def _when(days: int) -> str:
    if days < 0:
        return f"{-days} days ago"
    if days == 0:
        return "today"
    return "tomorrow" if days == 1 else f"in {days} days"


class OfflineEmailDrafter:
    """Fills a template per action with the order's facts."""

    engine = OFFLINE_ENGINE

    def draft(self, request: DraftRequest) -> EmailDraft:
        """A short, specific follow-up."""
        template = _TEMPLATES[request.resolution]
        close = request.scheduled_close
        lines = [
            f"{template.greeting},",
            "",
            f"I'm following up on order {request.order_number} for "
            f"{request.property_address}, scheduled to close on {_long_date(close)} "
            f"({_when(request.days_to_close)}).",
            "",
            template.ask,
        ]
        if request.issues:
            lines += ["", "Still open on our side:", *(f"- {issue}" for issue in request.issues)]
        lines += [
            "",
            f"Could you get this to us by {_deadline(close, request.days_to_close)}? "
            "If anything is holding it up, please let me know so we can protect the closing date.",
            "",
            "Thank you,",
            request.processor or "Closing team",
        ]
        subject = (
            f"{request.order_number}: {request.action_title.lower()} before the "
            f"{close:%b} {close.day} closing"
        )
        return EmailDraft(
            recipient=template.recipient,
            subject=subject,
            body="\n".join(lines),
            engine=self.engine,
        )


# ------------------------------------------------------------------ Ask the Copilot

_CAUSE_WORDS: dict[DelayCause, tuple[str, ...]] = {
    DelayCause.TITLE: ("title", "lien", "payoff", "vesting", "judgment", "commitment"),
    DelayCause.CONDITIONS: ("condition", "underwrit"),
    DelayCause.TAXES: ("tax",),
    DelayCause.DOCUMENTS: ("document", "docs", "hoa", "survey", "insurance"),
}
_CAUSE_NAME = {
    DelayCause.TITLE: "title",
    DelayCause.CONDITIONS: "lender-condition",
    DelayCause.TAXES: "tax",
    DelayCause.DOCUMENTS: "document",
}
_TIER_WORDS = {"high": RiskTier.HIGH, "medium": RiskTier.MEDIUM, "low": RiskTier.LOW}
_LOAN_TYPES = ("fha", "va", "usda", "conventional")
_ORDER_REF = re.compile(r"\b(?:ctc[-\s]?)?(0\d{4})\b", re.IGNORECASE)
_WITHIN = re.compile(r"\b(?:within|next|in|under)\s+(\d{1,2})\s+days?\b")
_RANKING = re.compile(
    r"\b(riskiest|worst|top|most at risk|biggest risks?|focus|priorit(y|ies|i[sz]e))\b"
)
_MAX_CITED = 8
_MAX_LISTED = 3


@dataclass
class _Query:
    tiers: set[RiskTier] = field(default_factory=set)
    causes: set[DelayCause] = field(default_factory=set)
    max_days: int | None = None
    min_days: int | None = None
    window: str = ""
    processor: str | None = None
    loan_type: str | None = None
    purpose: str | None = None
    ranking: bool = False

    def has_filters(self) -> bool:
        return bool(
            self.tiers
            or self.causes
            or self.max_days is not None
            or self.processor
            or self.loan_type
            or self.purpose
        )

    def matches(self, item: QueueItem) -> bool:
        return (
            (not self.tiers or item.tier in self.tiers)
            and (not self.causes or item.cause in self.causes)
            and (self.max_days is None or item.days_to_close <= self.max_days)
            and (self.min_days is None or item.days_to_close >= self.min_days)
            and (self.processor is None or item.processor == self.processor)
            and (self.loan_type is None or item.loan_type.lower() == self.loan_type)
            and (self.purpose is None or item.loan_purpose.lower() == self.purpose)
        )

    def describe(self, count: int = 2) -> str:
        words: list[str] = []
        if self.tiers:
            words.append(
                " or ".join(t.value.lower() for t in sorted(self.tiers, key=str)) + "-risk"
            )
        if self.loan_type:
            words.append(
                self.loan_type.upper() if self.loan_type != "conventional" else "conventional"
            )
        if self.purpose:
            words.append(self.purpose)
        if self.causes:
            words.append(" or ".join(_CAUSE_NAME[c] for c in sorted(self.causes, key=str)))
        phrase = " ".join([*words, "order" if count == 1 else "orders"])
        if self.processor:
            phrase += f" handled by {self.processor}"
        if self.window:
            phrase += f" {self.window}"
        return phrase


def _parse_window(q: str, as_of: date, query: _Query) -> None:
    """Closing-date window: today, tomorrow, this/next week, within N days."""
    days_left_in_week = 6 - as_of.weekday()
    if "today" in q:
        query.max_days, query.window = 0, "closing today"
    elif "tomorrow" in q:
        query.max_days, query.window = 1, "closing by tomorrow"
    elif "next week" in q:
        query.min_days, query.max_days = days_left_in_week + 1, days_left_in_week + 7
        query.window = "closing next week"
    elif "this week" in q:
        query.max_days, query.window = days_left_in_week, "closing this week"
    elif match := _WITHIN.search(q):
        query.max_days = int(match.group(1))
        query.window = f"closing within {query.max_days} days"


def _parse(question: str, orders: Sequence[QueueItem], as_of: date) -> _Query:
    q = question.lower()
    query = _Query()
    for word, tier in _TIER_WORDS.items():
        if re.search(rf"\b{word}\b", q):
            query.tiers.add(tier)
    for cause, words in _CAUSE_WORDS.items():
        if any(re.search(rf"\b{w}", q) for w in words):
            query.causes.add(cause)
    _parse_window(q, as_of, query)
    for name in sorted({o.processor for o in orders if o.processor}):
        tokens = name.lower().split()
        if any(re.search(rf"\b{re.escape(t)}\b", q) for t in tokens if len(t) > 2):  # noqa: PLR2004
            query.processor = name
            break
    query.loan_type = next((t for t in _LOAN_TYPES if re.search(rf"\b{t}\b", q)), None)
    if re.search(r"\brefi(nance)?s?\b", q):
        query.purpose = "refinance"
    elif re.search(r"\bpurchases?\b", q):
        query.purpose = "purchase"
    query.ranking = bool(_RANKING.search(q))
    return query


def _pct(probability: float) -> str:
    return f"{round(probability * 100)}%"


def _money(amount: Decimal) -> str:
    millions = amount / Decimal(1_000_000)
    return f"${millions:.2f}M" if millions >= 1 else f"${amount / 1000:,.0f}K"


def _lower_first(text: str) -> str:
    return text[:1].lower() + text[1:]


def _order_line(o: QueueItem) -> str:
    return f"{o.order_number} ({_pct(o.probability)}, closes {_when(o.days_to_close)})"


class OfflineCopilot:
    """Answers common questions about open orders with filters and counts."""

    engine = OFFLINE_ENGINE

    def answer(
        self, question: str, orders: Sequence[QueueItem], briefing: Briefing
    ) -> CopilotAnswer:
        """An answer citing the matching orders."""
        by_number = {o.order_number: o for o in orders}
        referenced = [
            by_number[f"CTC-{m}"] for m in _ORDER_REF.findall(question) if f"CTC-{m}" in by_number
        ]
        if referenced:
            return self._about_orders(referenced)

        query = _parse(question, orders, briefing.as_of.date())
        if not query.has_filters() and not query.ranking:
            return self._overview(orders, briefing)

        matches = sorted((o for o in orders if query.matches(o)), key=lambda o: -o.probability)
        phrase = query.describe(len(matches)) if query.has_filters() else "open orders"
        if not matches:
            return CopilotAnswer(f"No open {phrase} right now.", (), self.engine)

        q = question.lower()
        volume = sum((o.loan_amount for o in matches), Decimal(0))
        money = f", {_money(volume)} in loans" if "volume" in q or "$" in q else ""
        top = matches[0]
        if query.ranking and not query.has_filters():
            text = "The riskiest open orders are " + ", ".join(
                _order_line(o) for o in matches[:_MAX_LISTED]
            )
        elif len(matches) == 1:
            text = f"One open {phrase}{money}: {_order_line(top)}"
        else:
            text = f"{len(matches)} open {phrase}{money}. Riskiest: " + ", ".join(
                _order_line(o) for o in matches[:_MAX_LISTED]
            )
        text += f". Start with {top.order_number} ({_lower_first(top.top_reason.rstrip('.'))})."
        return CopilotAnswer(text, tuple(o.order_number for o in matches[:_MAX_CITED]), self.engine)

    def _about_orders(self, referenced: list[QueueItem]) -> CopilotAnswer:
        parts = [
            f"{o.order_number} at {o.property_address} is {_pct(o.probability)} likely to miss "
            f"its closing ({o.tier.value.lower()} risk, most likely {_CAUSE_NAME[o.cause]}). "
            f"It closes {_when(o.days_to_close)}. Biggest issue: {o.top_reason.rstrip('.')}."
            for o in referenced
        ]
        return CopilotAnswer(
            " ".join(parts), tuple(o.order_number for o in referenced), self.engine
        )

    def _overview(self, orders: Sequence[QueueItem], briefing: Briefing) -> CopilotAnswer:
        risky = sorted((o for o in orders if o.tier is RiskTier.HIGH), key=lambda o: -o.probability)
        text = (
            f"Of {briefing.open_orders} open orders, {briefing.high} are high risk and "
            f"{briefing.medium} medium."
        )
        if briefing.top_cause is not None:
            text += (
                f" The most common cause among high-risk orders is "
                f"{_CAUSE_NAME[briefing.top_cause]} ({briefing.top_cause_high_count})."
            )
        text += (
            " Try: “high-risk title orders this week”, “how many FHA orders close within "
            "5 days?” or “tell me about CTC-05031”."
        )
        return CopilotAnswer(text, tuple(o.order_number for o in risky[:_MAX_CITED]), self.engine)
