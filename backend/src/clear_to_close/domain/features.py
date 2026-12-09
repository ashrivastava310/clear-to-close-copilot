"""The model's input features and how each is explained to a processor.

Every feature is a number known at the scoring moment (nothing from the future). Summary
statuses such as "clear to close" are deliberately left out: they restate the other features and
would crowd out the concrete reasons in explanations. The labels
turn model factors into plain English, and `RESOLUTIONS` define what "assume resolved" means
for the what-if switches on the order dossier.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass

from clear_to_close.domain.enums import DelayCause

OrderFeatures = Mapping[str, float]


def _days(v: float) -> str:
    return f"{v:.0f} day" + ("" if round(v) == 1 else "s")


def _yes(v: float) -> str:
    return "yes" if v >= 0.5 else "no"  # noqa: PLR2004


def _count(v: float) -> str:
    return f"{v:.0f}"


def _money_k(v: float) -> str:
    return f"${v:,.0f}K"


@dataclass(frozen=True, slots=True)
class FeatureSpec:
    """How one feature is shown to people. Yes/no features use `phrases` (when yes, when no)."""

    label: str
    show: Callable[[float], str]
    cause: DelayCause | None = None
    phrases: tuple[str, str] | None = None


FEATURES: dict[str, FeatureSpec] = {
    "days_to_close": FeatureSpec("Days until scheduled closing", _days),
    "order_age_days": FeatureSpec("Order age", _days),
    "loan_amount_k": FeatureSpec("Loan amount", _money_k),
    "is_fha": FeatureSpec(
        "FHA loan", _yes, DelayCause.CONDITIONS, phrases=("FHA loan", "Not an FHA loan")
    ),
    "is_va": FeatureSpec(
        "VA loan", _yes, DelayCause.CONDITIONS, phrases=("VA loan", "Not a VA loan")
    ),
    "is_usda": FeatureSpec(
        "USDA loan", _yes, DelayCause.CONDITIONS, phrases=("USDA loan", "Not a USDA loan")
    ),
    "is_refinance": FeatureSpec("Refinance", _yes, phrases=("Refinance", "Purchase")),
    "county_backlog_days": FeatureSpec("County recording backlog", _days, DelayCause.TITLE),
    "commitment_received": FeatureSpec(
        "Title commitment received",
        _yes,
        DelayCause.TITLE,
        phrases=("Title commitment received", "Title commitment not yet received"),
    ),
    "days_since_commitment": FeatureSpec("Days since title commitment", _days, DelayCause.TITLE),
    "open_title_requirements": FeatureSpec("Open title requirements", _count, DelayCause.TITLE),
    "open_liens_judgments": FeatureSpec("Open liens or judgments", _count, DelayCause.TITLE),
    "oldest_open_title_days": FeatureSpec("Oldest open title item", _days, DelayCause.TITLE),
    "vesting_mismatch": FeatureSpec(
        "Vesting name mismatch",
        _yes,
        DelayCause.TITLE,
        phrases=("Vesting name mismatch", "Vesting names match"),
    ),
    "estate_trust_poa": FeatureSpec(
        "Estate, trust or POA involved",
        _yes,
        DelayCause.TITLE,
        phrases=("Estate, trust or POA involved", "No estate, trust or POA"),
    ),
    "payoff_outstanding": FeatureSpec(
        "Payoff statement not received",
        _yes,
        DelayCause.TITLE,
        phrases=("Payoff statement not received", "Payoff statement received or not needed"),
    ),
    "payoff_wait_days": FeatureSpec("Waiting for payoff", _days, DelayCause.TITLE),
    "tax_cert_outstanding": FeatureSpec(
        "Tax certificate not received",
        _yes,
        DelayCause.TAXES,
        phrases=("Tax certificate not received", "Tax certificate received"),
    ),
    "tax_wait_days": FeatureSpec("Waiting for tax certificate", _days, DelayCause.TAXES),
    "delinquent_taxes": FeatureSpec(
        "Delinquent property taxes",
        _yes,
        DelayCause.TAXES,
        phrases=("Delinquent property taxes", "No delinquent taxes"),
    ),
    "taxes_due_before_close": FeatureSpec(
        "Taxes due before closing",
        _yes,
        DelayCause.TAXES,
        phrases=("Taxes due before closing", "No taxes due before closing"),
    ),
    "open_conditions": FeatureSpec("Open lender conditions", _count, DelayCause.CONDITIONS),
    "oldest_condition_days": FeatureSpec("Oldest open condition", _days, DelayCause.CONDITIONS),
    "documents_outstanding": FeatureSpec(
        "Closing documents outstanding", _count, DelayCause.DOCUMENTS
    ),
    "hoa_cert_outstanding": FeatureSpec(
        "HOA certificate outstanding",
        _yes,
        DelayCause.DOCUMENTS,
        phrases=("HOA certificate outstanding", "HOA certificate received or not needed"),
    ),
    "survey_outstanding": FeatureSpec(
        "Survey outstanding",
        _yes,
        DelayCause.DOCUMENTS,
        phrases=("Survey outstanding", "Survey received or not needed"),
    ),
    "days_in_current_status": FeatureSpec("Days in current status", _days),
    "in_curative": FeatureSpec(
        "In title curative",
        _yes,
        DelayCause.TITLE,
        phrases=("In title curative", "Not in title curative"),
    ),
    "pending_conditions": FeatureSpec(
        "Waiting on lender conditions",
        _yes,
        DelayCause.CONDITIONS,
        phrases=("Waiting on lender conditions", "Not waiting on lender conditions"),
    ),
}

FEATURE_NAMES: tuple[str, ...] = tuple(FEATURES)


@dataclass(frozen=True, slots=True)
class Resolution:
    """A what-if switch: which features change when an issue is assumed resolved."""

    key: str
    label: str
    sets: Mapping[str, float]


RESOLUTIONS: dict[str, Resolution] = {
    r.key: r
    for r in (
        Resolution(
            "payoff", "Payoff statement received", {"payoff_outstanding": 0, "payoff_wait_days": 0}
        ),
        Resolution("vesting", "Vesting mismatch cleared", {"vesting_mismatch": 0}),
        Resolution(
            "title_requirements",
            "Title requirements cleared",
            {"open_title_requirements": 0, "oldest_open_title_days": 0, "in_curative": 0},
        ),
        Resolution("liens", "Liens and judgments released", {"open_liens_judgments": 0}),
        Resolution(
            "tax_cert", "Tax certificate received", {"tax_cert_outstanding": 0, "tax_wait_days": 0}
        ),
        Resolution(
            "conditions",
            "Lender conditions cleared",
            {"open_conditions": 0, "oldest_condition_days": 0, "pending_conditions": 0},
        ),
        Resolution(
            "documents",
            "Closing documents received",
            {"documents_outstanding": 0, "hoa_cert_outstanding": 0, "survey_outstanding": 0},
        ),
    )
}

# Which switch resolves a factor, so the dossier can put a switch on the right ledger row.
RESOLUTION_FOR_FEATURE: dict[str, str] = {
    feature: r.key for r in RESOLUTIONS.values() for feature in r.sets
}


def describe(feature: str, value: float) -> str:
    """Plain-English text for one factor, for example 'Open lender conditions: 3'."""
    spec = FEATURES.get(feature)
    if spec is None:
        return feature
    if spec.phrases is not None:
        return spec.phrases[0] if value >= 0.5 else spec.phrases[1]  # noqa: PLR2004
    return f"{spec.label}: {spec.show(value)}"


def apply_resolutions(features: OrderFeatures, keys: list[str]) -> dict[str, float]:
    """Copy of the features with the chosen issues assumed resolved."""
    changed = dict(features)
    for key in keys:
        changed.update(RESOLUTIONS[key].sets)
    return changed
