"""Renders a synthetic title commitment for an order, to demo the title reader.

The text follows the usual commitment layout (Schedule B-I requirements, B-II exceptions). It
lists the order's open title items plus one or two new, fictional ones chosen from the order
number, so reading it visibly adds work to the order. Every name in it is invented.
"""

from __future__ import annotations

import textwrap
import zlib

from clear_to_close.application.dto import CommitmentFacts
from clear_to_close.domain.enums import TitleItemType

BANNER = "SYNTHETIC SAMPLE - NOT A REAL TITLE COMMITMENT - FOR DEMO USE ONLY"

STANDARD_REQUIREMENTS = (
    "Pay the agreed amount for the estate or interest to be insured.",
    "Pay the premiums, fees, and charges for the Policy to the Company.",
)
STANDARD_EXCEPTIONS = (
    "Rights or claims of parties in possession not shown by the Public Records.",
    "Easements, or claims of easements, not shown by the Public Records.",
    "Any encroachment, encumbrance, violation, or adverse circumstance that would be disclosed "
    "by an accurate and complete land survey of the Land.",
    "Taxes or special assessments that are not shown as existing liens by the Public Records.",
)
NEW_ITEMS: tuple[tuple[TitleItemType, str], ...] = (
    (
        TitleItemType.LIEN,
        "Mechanic's lien recorded by Ridgeline Roofing LLC in the amount of $8,450.00; "
        "obtain and record a release.",
    ),
    (
        TitleItemType.REQUIREMENT,
        "Subordination agreement for the UCC fixture filing covering a leased solar system.",
    ),
    (
        TitleItemType.JUDGMENT,
        "Abstract of judgment in favor of Lakeside Credit Union against the seller in the amount "
        "of $3,120.00; satisfy and release of record.",
    ),
    (
        TitleItemType.REQUIREMENT,
        "Owner's affidavit of no unrecorded improvements or repairs within the last 90 days.",
    ),
    (
        TitleItemType.TAX_LIEN,
        "Notice of state tax lien against the seller in the amount of $1,975.40; obtain release.",
    ),
)


def _numbered(lines: list[str]) -> str:
    return "\n".join(
        textwrap.fill(text, width=88, initial_indent=f"{n:>3}. ", subsequent_indent="     ")
        for n, text in enumerate(lines, start=1)
    )


def _new_items(order_number: str) -> list[str]:
    seed = zlib.crc32(order_number.encode())
    first = seed % len(NEW_ITEMS)
    picks = [NEW_ITEMS[first]]
    if seed % 3 == 0:
        picks.append(NEW_ITEMS[(first + 2) % len(NEW_ITEMS)])
    return [text for _, text in picks]


def render_commitment(facts: CommitmentFacts) -> str:
    """Plain-text synthetic commitment."""
    requirements = [
        *STANDARD_REQUIREMENTS,
        *(text for kind, text in facts.open_items if kind is not TitleItemType.EXCEPTION),
        *_new_items(facts.order_number),
    ]
    place = ", ".join(p for p in (facts.county and f"{facts.county} County", facts.state) if p)
    return "\n".join(
        [
            BANNER,
            "",
            "COMMITMENT FOR TITLE INSURANCE",
            "Issued by: Northwind Sample Title Company (fictional)",
            "",
            f"Commitment No.:          {facts.order_number}-C",
            f"Property:                {facts.property_address}",
            f"County / State:          {place}",
            "Proposed Insured:        Evergreen Sample Home Lending (fictional)",
            f"Proposed Policy Amount:  ${facts.loan_amount:,.2f}",
            f"Transaction:             {facts.loan_purpose.title()}",
            "",
            "SCHEDULE B, PART I - REQUIREMENTS",
            "All of the following Requirements must be met:",
            "",
            _numbered(requirements),
            "",
            "SCHEDULE B, PART II - EXCEPTIONS",
            "The Policy will not insure against loss or damage resulting from:",
            "",
            _numbered(list(STANDARD_EXCEPTIONS)),
            "",
            BANNER,
            "",
        ]
    )
