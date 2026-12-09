"""Next best actions for the issues that add most to an order's risk (rule-based, no LLM)."""

from __future__ import annotations

from dataclasses import dataclass

from clear_to_close.domain.scoring import RiskFactor


@dataclass(frozen=True, slots=True)
class Recommendation:
    """A suggested next step for the processor."""

    title: str
    detail: str
    resolution: str


_PLAYBOOK: dict[str, tuple[str, str]] = {
    "payoff": (
        "Chase the payoff statement",
        "Ask the current lender for a payoff good through the closing date.",
    ),
    "vesting": (
        "Resolve the vesting mismatch",
        "Get a name affidavit so deed and borrower names match.",
    ),
    "title_requirements": (
        "Clear open title requirements",
        "Work the Schedule B-I list with the examiner; start with the oldest.",
    ),
    "liens": (
        "Release liens and judgments",
        "Request recorded releases or payoff letters for each open lien.",
    ),
    "tax_cert": (
        "Get the tax certificate",
        "Follow up with the county tax office; confirm any delinquent amount.",
    ),
    "conditions": (
        "Clear lender conditions",
        "Send the borrower the outstanding items and confirm with the underwriter.",
    ),
    "documents": (
        "Collect closing documents",
        "Follow up on the HOA certificate, survey and other outstanding documents.",
    ),
}
MAX_RECOMMENDATIONS = 3


def recommend(factors: tuple[RiskFactor, ...]) -> tuple[Recommendation, ...]:
    """Up to three actions, for the resolvable factors that add the most risk."""
    seen: list[str] = []
    for factor in sorted(factors, key=lambda f: -f.points):
        # Only real open issues: positive contribution AND the feature shows something outstanding.
        key = factor.resolution
        if key and factor.points > 0 and factor.value > 0 and key not in seen:
            seen.append(key)
    return tuple(
        Recommendation(_PLAYBOOK[key][0], _PLAYBOOK[key][1], key)
        for key in seen[:MAX_RECOMMENDATIONS]
    )
