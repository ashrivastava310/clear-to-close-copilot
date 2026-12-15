"""AI assistant endpoints (ADR-0010): title reader, email drafts, Ask the Copilot."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import PlainTextResponse

from clear_to_close.api.dependencies import (
    get_ask_copilot,
    get_assistant_status,
    get_draft_action_email,
    get_explain_order_risk,
    get_max_upload_bytes,
    get_read_title_commitment,
    get_sample_commitment,
)
from clear_to_close.api.routers.risk import OrderNumber
from clear_to_close.api.schemas.assistant import (
    AskRequest,
    AskResponse,
    AssistantStatusResponse,
    DraftRequestBody,
    DraftResponse,
    ExtractedItemResponse,
    ReferenceNoteResponse,
    RiskExplanationResponse,
    TitleReadResponse,
)
from clear_to_close.api.schemas.problem import ProblemDetail
from clear_to_close.api.security import Authenticated
from clear_to_close.application.use_cases.assistant import (
    AskCopilot,
    DraftActionEmail,
    GetSampleCommitment,
    ReadTitleCommitment,
)
from clear_to_close.application.use_cases.explain_risk import ExplainOrderRisk

router = APIRouter(
    tags=["assistant"],
    responses={401: {"model": ProblemDetail, "description": "Missing or invalid API key"}},
)
_NOT_FOUND: dict[int | str, dict[str, Any]] = {
    404: {"model": ProblemDetail, "description": "Order not found"}
}


@router.get("/assistant/status", summary="Which AI engine is active")
def assistant_status(
    _actor: Authenticated,
    status: Annotated[AssistantStatusResponse, Depends(get_assistant_status)],
) -> AssistantStatusResponse:
    """Offline rules, or the configured LLM with offline fallback."""
    return status


@router.get(
    "/orders/{order_number}/sample-commitment",
    summary="Synthetic title commitment for demos",
    response_class=PlainTextResponse,
    responses=_NOT_FOUND,
)
def sample_commitment(
    _actor: Authenticated,
    order_number: OrderNumber,
    use_case: Annotated[GetSampleCommitment, Depends(get_sample_commitment)],
) -> PlainTextResponse:
    """A clearly marked synthetic commitment for the order, as a .txt download."""
    return PlainTextResponse(
        use_case.execute(order_number),
        headers={
            "Content-Disposition": f'attachment; filename="{order_number}-sample-commitment.txt"'
        },
    )


@router.post(
    "/orders/{order_number}/title-commitment",
    summary="Read a title commitment",
    responses={
        **_NOT_FOUND,
        422: {"model": ProblemDetail, "description": "Unsupported or unreadable file"},
    },
)
async def read_title_commitment(
    actor: Authenticated,
    order_number: OrderNumber,
    file: Annotated[UploadFile, File(description=".txt or .pdf title commitment")],
    use_case: Annotated[ReadTitleCommitment, Depends(get_read_title_commitment)],
    max_bytes: Annotated[int, Depends(get_max_upload_bytes)],
) -> TitleReadResponse:
    """Stores the file, adds new open items to the order and re-scores it."""
    content = await file.read(max_bytes + 1)  # one byte more, so oversize files are detected
    # Reading can wait on the AI model for seconds: run it off the event loop so the rest of
    # the app keeps answering meanwhile.
    r = await run_in_threadpool(
        use_case.execute, order_number, file.filename or "upload", content, actor
    )
    return TitleReadResponse(
        order_number=r.order_number,
        document_id=r.document_id,
        file_name=r.file_name,
        items=[
            ExtractedItemResponse(
                item_type=i.item_type.value, description=i.description, amount=i.amount
            )
            for i in r.items
        ],
        new_items=r.new_items,
        engine=r.engine,
        probability_before=r.probability_before,
        probability_after=r.probability_after,
    )


@router.post(
    "/orders/{order_number}/drafts", summary="Draft a follow-up email", responses=_NOT_FOUND
)
def draft_email(
    _actor: Authenticated,
    order_number: OrderNumber,
    body: DraftRequestBody,
    use_case: Annotated[DraftActionEmail, Depends(get_draft_action_email)],
) -> DraftResponse:
    """A draft for one recommended action. Nothing is sent."""
    d = use_case.execute(order_number, body.action, quick=body.quick)
    return DraftResponse(recipient=d.recipient, subject=d.subject, body=d.body, engine=d.engine)


@router.post("/copilot/ask", summary="Ask the Copilot about open orders")
def ask_copilot(
    _actor: Authenticated,
    body: AskRequest,
    use_case: Annotated[AskCopilot, Depends(get_ask_copilot)],
) -> AskResponse:
    """An answer that only cites orders that exist."""
    a = use_case.execute(body.question)
    return AskResponse(answer=a.answer, order_numbers=list(a.order_numbers), engine=a.engine)


@router.get(
    "/orders/{order_number}/risk-explanation",
    summary="Why this order is at risk, in plain English",
    responses={404: {"model": ProblemDetail, "description": "Order not found or feature off"}},
)
def risk_explanation(
    _actor: Authenticated,
    order_number: OrderNumber,
    use_case: Annotated[ExplainOrderRisk, Depends(get_explain_order_risk)],
) -> RiskExplanationResponse:
    """Explains the model's own score and drivers; it never changes them (ADR-0003, ADR-0012)."""
    e = use_case.execute(order_number)
    return RiskExplanationResponse(
        order_number=e.order_number,
        summary=e.summary,
        next_step=e.next_step,
        sources=[
            ReferenceNoteResponse(key=n.key, title=n.title, source=n.source) for n in e.sources
        ],
        engine=e.engine,
    )
