"""AI assistant API contract (ADR-0010)."""

from __future__ import annotations

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

from clear_to_close.api.schemas.risk import ResolutionKey

ItemType = Literal["REQUIREMENT", "EXCEPTION", "LIEN", "JUDGMENT", "TAX_LIEN"]


class AssistantStatusResponse(BaseModel):
    """Which engine answers AI requests."""

    engine: str
    external: bool = Field(description="True when an external LLM provider is used.")


class ExtractedItemResponse(BaseModel):
    """One item read from a commitment."""

    item_type: ItemType
    description: str
    amount: Decimal | None


class TitleReadResponse(BaseModel):
    """Outcome of reading a commitment."""

    order_number: str
    document_id: int
    file_name: str
    items: list[ExtractedItemResponse]
    new_items: int
    engine: str
    probability_before: float | None
    probability_after: float | None


class DraftRequestBody(BaseModel):
    """Which recommended action to draft an email for."""

    action: ResolutionKey
    quick: bool = Field(
        default=False,
        description="Use the instant template instead of waiting for the AI model.",
    )


class DraftResponse(BaseModel):
    """A follow-up email for the processor to review. The system never sends it."""

    recipient: str
    subject: str
    body: str
    engine: str


class AskRequest(BaseModel):
    """A question about open orders."""

    question: str = Field(min_length=2, max_length=500)


class AskResponse(BaseModel):
    """An answer grounded in open-order data."""

    answer: str
    order_numbers: list[str]
    engine: str


class ReferenceNoteResponse(BaseModel):
    """An approved reference note an explanation drew on."""

    key: str
    title: str
    source: str


class RiskExplanationResponse(BaseModel):
    """Plain-English reasons an order is at risk (ADR-0012). The score is the model's."""

    order_number: str
    summary: str
    next_step: str
    sources: list[ReferenceNoteResponse]
    engine: str
