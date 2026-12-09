"""ORM models: the source of truth for the database schema.

See docs/database-schema.md for the reasoning behind tables, constraints and indexes.
Every change here needs an Alembic migration.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    column,
    func,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from clear_to_close.domain.enums import (
    ActionStatus,
    DataSource,
    DelayCause,
    DocumentType,
    ExtractionStatus,
    ItemStatus,
    LoanPurpose,
    LoanType,
    OrderStatus,
    TitleItemType,
)
from clear_to_close.domain.risk import RiskTier
from clear_to_close.infrastructure.persistence.base import Base, TimestampMixin
from clear_to_close.infrastructure.persistence.types import UtcDateTime, str_enum

STATE_CODE_LENGTH = 2
SHA256_HEX_LENGTH = 64
_CASCADE = "CASCADE"
_RESTRICT = "NO ACTION"  # SQL Server has no RESTRICT; NO ACTION behaves the same here

# ------------------------------------------------------------------ reference data


class StateModel(Base):
    """US state."""

    __tablename__ = "states"

    code: Mapped[str] = mapped_column(String(2), primary_key=True)
    name: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)

    counties: Mapped[list[CountyModel]] = relationship(back_populates="state")

    __table_args__ = (
        CheckConstraint(func.length(column("code")) == STATE_CODE_LENGTH, name="code_length"),
    )


class CountyModel(Base):
    """County, with its typical recording backlog."""

    __tablename__ = "counties"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    state_code: Mapped[str] = mapped_column(
        ForeignKey("states.code", ondelete=_RESTRICT), nullable=False
    )
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    recording_backlog_days: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    state: Mapped[StateModel] = relationship(back_populates="counties")

    __table_args__ = (
        UniqueConstraint("state_code", "name"),
        CheckConstraint("recording_backlog_days >= 0", name="backlog_non_negative"),
    )


class ProcessorModel(TimestampMixin, Base):
    """Fictional processor who works orders."""

    __tablename__ = "processors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    team: Mapped[str] = mapped_column(String(50), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


# ------------------------------------------------------------------ orders


class OrderModel(TimestampMixin, Base):
    """A mortgage closing order. Synthetic by construction (ADR-0005)."""

    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_number: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    property_address: Mapped[str] = mapped_column(String(160), nullable=False, server_default="")
    county_id: Mapped[int] = mapped_column(
        ForeignKey("counties.id", ondelete=_RESTRICT), nullable=False, index=True
    )
    processor_id: Mapped[int] = mapped_column(
        ForeignKey("processors.id", ondelete=_RESTRICT), nullable=False, index=True
    )
    loan_type: Mapped[LoanType] = mapped_column(str_enum(LoanType), nullable=False)
    loan_purpose: Mapped[LoanPurpose] = mapped_column(str_enum(LoanPurpose), nullable=False)
    loan_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    opened_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    scheduled_close_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    actual_close_date: Mapped[date | None] = mapped_column(Date)
    reschedule_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    current_status: Mapped[OrderStatus] = mapped_column(
        str_enum(OrderStatus), nullable=False, index=True
    )
    is_synthetic: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=true()
    )

    title_record: Mapped[TitleRecordModel | None] = relationship(
        back_populates="order", cascade="all, delete-orphan", uselist=False
    )
    tax_record: Mapped[TaxRecordModel | None] = relationship(
        back_populates="order", cascade="all, delete-orphan", uselist=False
    )
    title_items: Mapped[list[TitleItemModel]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )
    conditions: Mapped[list[LenderConditionModel]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )
    documents: Mapped[list[OrderDocumentModel]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )
    status_history: Mapped[list[OrderStatusHistoryModel]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
        order_by="OrderStatusHistoryModel.entered_at",
    )
    predictions: Mapped[list[RiskPredictionModel]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint("loan_amount > 0", name="loan_amount_positive"),
        CheckConstraint("reschedule_count >= 0", name="reschedule_count_non_negative"),
        CheckConstraint("is_synthetic = 1", name="synthetic_only"),
    )


class TitleRecordModel(Base):
    """One-to-one title summary for an order."""

    __tablename__ = "title_records"

    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id", ondelete=_CASCADE), primary_key=True
    )
    commitment_received_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    vesting_mismatch: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    estate_trust_poa: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    payoff_requested_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    payoff_received_at: Mapped[datetime | None] = mapped_column(UtcDateTime)

    order: Mapped[OrderModel] = relationship(back_populates="title_record")


class DocumentUploadModel(Base):
    """A file uploaded for an order, with its extraction result."""

    __tablename__ = "document_uploads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id", ondelete=_CASCADE), nullable=False, index=True
    )
    doc_type: Mapped[DocumentType] = mapped_column(str_enum(DocumentType), nullable=False)
    original_file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_file_name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    extraction_status: Mapped[ExtractionStatus] = mapped_column(
        str_enum(ExtractionStatus), nullable=False, default=ExtractionStatus.PENDING
    )
    extracted_json: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    uploaded_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    __table_args__ = (
        CheckConstraint("size_bytes > 0", name="size_positive"),
        CheckConstraint(func.length(column("sha256")) == SHA256_HEX_LENGTH, name="sha256_length"),
    )


class TitleItemModel(Base):
    """A title requirement, exception, lien or judgment."""

    __tablename__ = "title_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id", ondelete=_CASCADE), nullable=False
    )
    item_type: Mapped[TitleItemType] = mapped_column(str_enum(TitleItemType), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[ItemStatus] = mapped_column(
        str_enum(ItemStatus), nullable=False, default=ItemStatus.OPEN
    )
    source: Mapped[DataSource] = mapped_column(str_enum(DataSource), nullable=False)
    document_upload_id: Mapped[int | None] = mapped_column(
        # NO ACTION, not SET NULL: SQL Server rejects a second cascade path from orders.
        ForeignKey("document_uploads.id", ondelete=_RESTRICT)
    )
    opened_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    cleared_at: Mapped[datetime | None] = mapped_column(UtcDateTime)

    order: Mapped[OrderModel] = relationship(back_populates="title_items")

    __table_args__ = (
        Index(None, "order_id", "status"),
        CheckConstraint(
            "cleared_at IS NULL OR cleared_at >= opened_at", name="cleared_after_opened"
        ),
    )


class TaxRecordModel(Base):
    """One-to-one property tax status for an order."""

    __tablename__ = "tax_records"

    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id", ondelete=_CASCADE), primary_key=True
    )
    tax_cert_requested_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    tax_cert_received_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    delinquent_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00")
    )
    taxes_due_before_close: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    next_due_date: Mapped[date | None] = mapped_column(Date)

    order: Mapped[OrderModel] = relationship(back_populates="tax_record")

    __table_args__ = (CheckConstraint("delinquent_amount >= 0", name="delinquent_non_negative"),)


class LenderConditionModel(Base):
    """An underwriting condition that must be cleared before closing."""

    __tablename__ = "lender_conditions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id", ondelete=_CASCADE), nullable=False
    )
    condition_type: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    opened_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    cleared_at: Mapped[datetime | None] = mapped_column(UtcDateTime)

    order: Mapped[OrderModel] = relationship(back_populates="conditions")

    __table_args__ = (
        Index(None, "order_id", "cleared_at"),
        CheckConstraint(
            "cleared_at IS NULL OR cleared_at >= opened_at", name="cleared_after_opened"
        ),
    )


class OrderDocumentModel(Base):
    """A document required for closing and whether it has arrived."""

    __tablename__ = "order_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id", ondelete=_CASCADE), nullable=False
    )
    doc_type: Mapped[DocumentType] = mapped_column(str_enum(DocumentType), nullable=False)
    requested_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    received_at: Mapped[datetime | None] = mapped_column(UtcDateTime)

    order: Mapped[OrderModel] = relationship(back_populates="documents")

    __table_args__ = (
        UniqueConstraint("order_id", "doc_type"),
        CheckConstraint(
            "received_at IS NULL OR received_at >= requested_at", name="received_after_requested"
        ),
    )


class OrderStatusHistoryModel(Base):
    """One status change of an order."""

    __tablename__ = "order_status_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id", ondelete=_CASCADE), nullable=False
    )
    status: Mapped[OrderStatus] = mapped_column(str_enum(OrderStatus), nullable=False)
    entered_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)

    order: Mapped[OrderModel] = relationship(back_populates="status_history")

    __table_args__ = (Index(None, "order_id", "entered_at"),)


# ------------------------------------------------------------------ predictions


class ModelVersionModel(Base):
    """A trained model artifact and its metrics."""

    __tablename__ = "model_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    model_name: Mapped[str] = mapped_column(String(50), nullable=False)
    version: Mapped[str] = mapped_column(String(30), nullable=False)
    trained_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    metrics_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    artifact_path: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    __table_args__ = (UniqueConstraint("model_name", "version"),)


class RiskPredictionModel(Base):
    """One scoring of one order by one model version."""

    __tablename__ = "risk_predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id", ondelete=_CASCADE), nullable=False
    )
    model_version_id: Mapped[int] = mapped_column(
        ForeignKey("model_versions.id", ondelete=_RESTRICT), nullable=False
    )
    scored_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False)
    delay_probability: Mapped[float] = mapped_column(Float, nullable=False)
    risk_tier: Mapped[RiskTier] = mapped_column(str_enum(RiskTier), nullable=False, index=True)
    predicted_cause: Mapped[DelayCause] = mapped_column(str_enum(DelayCause), nullable=False)
    cause_confidence: Mapped[float] = mapped_column(Float, nullable=False)

    order: Mapped[OrderModel] = relationship(back_populates="predictions")
    factors: Mapped[list[PredictionFactorModel]] = relationship(
        back_populates="prediction",
        cascade="all, delete-orphan",
        order_by="PredictionFactorModel.rank",
    )
    actions: Mapped[list[RecommendedActionModel]] = relationship(
        back_populates="prediction", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index(None, "order_id", "scored_at"),
        CheckConstraint(
            "delay_probability >= 0 AND delay_probability <= 1", name="probability_range"
        ),
        CheckConstraint("cause_confidence >= 0 AND cause_confidence <= 1", name="confidence_range"),
    )


class PredictionFactorModel(Base):
    """One ranked SHAP contributor to a prediction."""

    __tablename__ = "prediction_factors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    prediction_id: Mapped[int] = mapped_column(
        ForeignKey("risk_predictions.id", ondelete=_CASCADE), nullable=False
    )
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    feature_name: Mapped[str] = mapped_column(String(64), nullable=False)
    feature_value: Mapped[str] = mapped_column(String(64), nullable=False)
    contribution: Mapped[float] = mapped_column(Float, nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)

    prediction: Mapped[RiskPredictionModel] = relationship(back_populates="factors")

    __table_args__ = (
        UniqueConstraint("prediction_id", "rank"),
        CheckConstraint("rank >= 1", name="rank_positive"),
    )


class RecommendedActionModel(TimestampMixin, Base):
    """A suggested next step, with an optional drafted message."""

    __tablename__ = "recommended_actions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    prediction_id: Mapped[int] = mapped_column(
        ForeignKey("risk_predictions.id", ondelete=_CASCADE), nullable=False, index=True
    )
    action_type: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    draft_text: Mapped[str | None] = mapped_column(Text)
    status: Mapped[ActionStatus] = mapped_column(
        str_enum(ActionStatus), nullable=False, default=ActionStatus.DRAFT
    )

    prediction: Mapped[RiskPredictionModel] = relationship(back_populates="actions")


# ------------------------------------------------------------------ audit


class AuditLogModel(Base):
    """Append-only record of significant actions."""

    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    occurred_at: Mapped[datetime] = mapped_column(UtcDateTime, nullable=False, index=True)
    actor: Mapped[str] = mapped_column(String(100), nullable=False)
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    entity_id: Mapped[str | None] = mapped_column(String(50))
    request_id: Mapped[str | None] = mapped_column(String(64))
    details_json: Mapped[dict[str, Any] | None] = mapped_column(JSON)

    __table_args__ = (Index(None, "entity_type", "entity_id"),)
