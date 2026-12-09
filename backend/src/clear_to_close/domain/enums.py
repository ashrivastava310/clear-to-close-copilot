"""Business enumerations shared across the system."""

from __future__ import annotations

from enum import StrEnum


class LoanType(StrEnum):
    """Type of mortgage loan."""

    CONVENTIONAL = "CONVENTIONAL"
    FHA = "FHA"
    VA = "VA"
    USDA = "USDA"


class LoanPurpose(StrEnum):
    """Why the loan is being made."""

    PURCHASE = "PURCHASE"
    REFINANCE = "REFINANCE"


class OrderStatus(StrEnum):
    """Lifecycle status of a closing order."""

    OPENED = "OPENED"
    TITLE_SEARCH = "TITLE_SEARCH"
    COMMITMENT_ISSUED = "COMMITMENT_ISSUED"
    CURATIVE = "CURATIVE"
    PENDING_CONDITIONS = "PENDING_CONDITIONS"
    CLEAR_TO_CLOSE = "CLEAR_TO_CLOSE"
    SCHEDULED = "SCHEDULED"
    CLOSED = "CLOSED"
    CANCELLED = "CANCELLED"


class TitleItemType(StrEnum):
    """Kind of item listed on or derived from a title commitment."""

    REQUIREMENT = "REQUIREMENT"
    EXCEPTION = "EXCEPTION"
    LIEN = "LIEN"
    JUDGMENT = "JUDGMENT"
    TAX_LIEN = "TAX_LIEN"


class ItemStatus(StrEnum):
    """Whether an item still needs work."""

    OPEN = "OPEN"
    CLEARED = "CLEARED"


class DataSource(StrEnum):
    """Where a record came from."""

    GENERATED = "GENERATED"
    EXTRACTED = "EXTRACTED"
    MANUAL = "MANUAL"


class DocumentType(StrEnum):
    """Documents tracked for closing."""

    PAYOFF = "PAYOFF"
    HOA_CERT = "HOA_CERT"
    SURVEY = "SURVEY"
    BORROWER_ID = "BORROWER_ID"
    INSURANCE = "INSURANCE"
    TITLE_COMMITMENT = "TITLE_COMMITMENT"
    OTHER = "OTHER"


class ExtractionStatus(StrEnum):
    """State of document data extraction."""

    PENDING = "PENDING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"


class DelayCause(StrEnum):
    """Most likely reason an order will miss its closing date."""

    TITLE = "TITLE"
    CONDITIONS = "CONDITIONS"
    TAXES = "TAXES"
    DOCUMENTS = "DOCUMENTS"


class ActionStatus(StrEnum):
    """Lifecycle of a recommended action."""

    DRAFT = "DRAFT"
    ACCEPTED = "ACCEPTED"
    DISMISSED = "DISMISSED"
