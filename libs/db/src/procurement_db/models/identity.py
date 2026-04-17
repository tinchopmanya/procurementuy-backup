from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from procurement_db.base import Base


class IdentifierSchemeCatalog(Base):
    __tablename__ = "identifier_scheme_catalog"

    code: Mapped[str] = mapped_column(String(64), primary_key=True)
    label: Mapped[str] = mapped_column(String(255), nullable=False)
    country_code: Mapped[str | None] = mapped_column(String(8), nullable=True)
    normalizer_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="1")
    metadata_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class Entity(Base):
    __tablename__ = "entity"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False, default="supplier", server_default="supplier")
    canonical_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    normalized_name: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    lifecycle_status: Mapped[str] = mapped_column(String(32), nullable=False, default="active", server_default="active")
    metadata_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class EntityIdentifier(Base):
    __tablename__ = "entity_identifier"
    __table_args__ = (
        UniqueConstraint("entity_id", "scheme_code", "normalized_value", name="uq_entity_identifier_entity_scheme_value"),
        Index("ix_entity_identifier_scheme_normalized", "scheme_code", "normalized_value"),
        Index("ix_entity_identifier_entity_active", "entity_id", "is_active"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    entity_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("entity.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    scheme_code: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("identifier_scheme_catalog.code", ondelete="RESTRICT"),
        nullable=False,
    )
    raw_value: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_value: Mapped[str] = mapped_column(String(255), nullable=False)
    country_code: Mapped[str | None] = mapped_column(String(8), nullable=True)
    source_system: Mapped[str | None] = mapped_column(String(64), nullable=True)
    confidence_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="0")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="1")
    review_status: Mapped[str] = mapped_column(String(32), nullable=False, default="confirmed", server_default="confirmed")
    metadata_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class EntityIdentifierConflict(Base):
    __tablename__ = "entity_identifier_conflict"
    __table_args__ = (Index("ix_entity_identifier_conflict_scheme_normalized", "scheme_code", "normalized_value"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    scheme_code: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("identifier_scheme_catalog.code", ondelete="RESTRICT"),
        nullable=False,
    )
    normalized_value: Mapped[str] = mapped_column(String(255), nullable=False)
    left_entity_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("entity.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    right_entity_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("entity.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    conflict_type: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="duplicate_identifier",
        server_default="duplicate_identifier",
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="open", server_default="open")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class EntityMatchReview(Base):
    __tablename__ = "entity_match_review"
    __table_args__ = (Index("ix_entity_match_review_scheme_normalized", "scheme_code", "normalized_value"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    review_key: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    scheme_code: Mapped[str | None] = mapped_column(
        String(64),
        ForeignKey("identifier_scheme_catalog.code", ondelete="RESTRICT"),
        nullable=True,
    )
    normalized_value: Mapped[str | None] = mapped_column(String(255), nullable=True)
    candidate_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="open", server_default="open")
    decision: Mapped[str | None] = mapped_column(String(64), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SupplierView(Base):
    __tablename__ = "supplier_view"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    entity_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("entity.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    supplier_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("suppliers.id", ondelete="SET NULL"),
        nullable=True,
        unique=True,
        index=True,
    )
    supplier_tax_id: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    canonical_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    normalized_name: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    rupe_status: Mapped[str | None] = mapped_column(String(64), nullable=True)
    dgi_cert_status: Mapped[str | None] = mapped_column(String(64), nullable=True)
    coverage_status: Mapped[str] = mapped_column(String(32), nullable=False, default="partial", server_default="partial")
    last_activity_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
