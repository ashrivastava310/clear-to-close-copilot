"""SQLAlchemy implementation of the TitleStore port."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload, sessionmaker

from clear_to_close.application.dto import CommitmentFacts, ExtractedTitleItem
from clear_to_close.application.ports import StoredUpload
from clear_to_close.application.request_context import get_request_id
from clear_to_close.domain.enums import (
    DataSource,
    DocumentType,
    ExtractionStatus,
    ItemStatus,
)
from clear_to_close.infrastructure.persistence.models import (
    AuditLogModel,
    CountyModel,
    DocumentUploadModel,
    OrderModel,
    TitleItemModel,
)


def _key(text: str) -> str:
    """Comparison key so the same item read twice is not stored twice."""
    return " ".join("".join(ch for ch in text.lower() if ch.isalnum() or ch == " ").split())


class SqlAlchemyTitleStore:
    """Stores uploads, extracted title items and an audit entry in one transaction."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sessions = session_factory

    @staticmethod
    def _order(session: Session, order_number: str) -> OrderModel | None:
        return session.scalars(
            select(OrderModel).where(OrderModel.order_number == order_number)
        ).first()

    def order_id(self, order_number: str) -> int | None:
        """Id of an open order."""
        with self._sessions() as session:
            order = self._order(session, order_number)
            return order.id if order and order.actual_close_date is None else None

    def save_reading(
        self,
        order_id: int,
        upload: StoredUpload,
        items: Sequence[ExtractedTitleItem],
        *,
        engine: str,
        at: datetime,
        actor: str,
    ) -> tuple[int, int]:
        """Insert the upload and the items not already open; returns (document id, new items)."""
        with self._sessions.begin() as session:
            open_keys = {
                _key(t.description)
                for t in session.scalars(
                    select(TitleItemModel).where(
                        TitleItemModel.order_id == order_id,
                        TitleItemModel.status == ItemStatus.OPEN,
                    )
                )
                if t.cleared_at is None or t.cleared_at > at
            }
            document = DocumentUploadModel(
                order_id=order_id,
                doc_type=DocumentType.TITLE_COMMITMENT,
                original_file_name=upload.original_file_name,
                stored_file_name=upload.stored_file_name,
                sha256=upload.sha256,
                size_bytes=upload.size_bytes,
                extraction_status=ExtractionStatus.SUCCEEDED,
                extracted_json={
                    "engine": engine,
                    "items": [
                        {
                            "item_type": i.item_type.value,
                            "description": i.description,
                            "amount": str(i.amount) if i.amount is not None else None,
                        }
                        for i in items
                    ],
                },
                uploaded_at=at,
            )
            session.add(document)
            session.flush()

            new = 0
            for item in items:
                key = _key(item.description)
                if not key or key in open_keys:
                    continue
                open_keys.add(key)
                session.add(
                    TitleItemModel(
                        order_id=order_id,
                        item_type=item.item_type,
                        description=item.description,
                        status=ItemStatus.OPEN,
                        source=DataSource.EXTRACTED,
                        document_upload_id=document.id,
                        opened_at=at,
                    )
                )
                new += 1

            session.add(
                AuditLogModel(
                    occurred_at=at,
                    actor=actor[:100],
                    action="TITLE_COMMITMENT_READ",
                    entity_type="order",
                    entity_id=str(order_id),
                    request_id=get_request_id(),
                    details_json={
                        "document_id": document.id,
                        "items": len(items),
                        "new_items": new,
                        "engine": engine,
                    },
                )
            )
            return document.id, new

    def commitment_facts(self, order_number: str) -> CommitmentFacts | None:
        """Facts for a synthetic sample commitment."""
        with self._sessions() as session:
            order = session.scalars(
                select(OrderModel)
                .where(OrderModel.order_number == order_number)
                .options(selectinload(OrderModel.title_items))
            ).first()
            if order is None:
                return None
            county = session.get(CountyModel, order.county_id)
            return CommitmentFacts(
                order_number=order.order_number,
                property_address=order.property_address,
                county=county.name if county else "",
                state=county.state_code if county else "",
                loan_amount=order.loan_amount,
                loan_purpose=order.loan_purpose.value,
                open_items=tuple(
                    (t.item_type, t.description)
                    for t in order.title_items
                    if t.status is ItemStatus.OPEN and t.cleared_at is None
                ),
            )
