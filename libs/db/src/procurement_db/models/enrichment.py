import uuid
from datetime import date, datetime

from sqlalchemy import JSON, Date, DateTime, Float, ForeignKey, String, Text, UniqueConstraint, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from procurement_db.base import Base


class Supplier(Base):
    __tablename__ = "suppliers"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    tax_id: Mapped[str] = mapped_column(String(32), nullable=False, unique=True, index=True)
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    normalized_name: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    identity_source: Mapped[str | None] = mapped_column(String(64), nullable=True)

    rupe_status: Mapped[str | None] = mapped_column(String(64), nullable=True)
    rupe_country: Mapped[str | None] = mapped_column(String(128), nullable=True)
    rupe_address: Mapped[str | None] = mapped_column(Text, nullable=True)
    rupe_locality: Mapped[str | None] = mapped_column(String(255), nullable=True)
    rupe_department: Mapped[str | None] = mapped_column(String(255), nullable=True)
    rupe_snapshot_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("source_snapshots.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    rupe_raw_record_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("raw_records.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    rupe_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rupe_metadata_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    dgi_cert_status: Mapped[str | None] = mapped_column(String(64), nullable=True)
    dgi_cert_issue_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    dgi_cert_expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    dgi_denomination: Mapped[str | None] = mapped_column(String(255), nullable=True)
    dgi_fiscal_address: Mapped[str | None] = mapped_column(Text, nullable=True)
    dgi_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    last_activity_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class DgiCertificateCheck(Base):
    __tablename__ = "dgi_certificate_checks"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    supplier_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("suppliers.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    tax_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(64), nullable=False)
    issue_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    denomination: Mapped[str | None] = mapped_column(String(255), nullable=True)
    fiscal_address: Mapped[str | None] = mapped_column(Text, nullable=True)
    checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    query_mode: Mapped[str] = mapped_column(String(64), nullable=False, default="live_soap", server_default="live_soap")
    source_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    response_payload: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class FxRate(Base):
    __tablename__ = "fx_rates"
    __table_args__ = (UniqueConstraint("rate_date", "currency_code", "rate_kind", name="uq_fx_rates_date_currency_kind"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    rate_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    currency_code: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    rate_to_uyu: Mapped[float] = mapped_column(Float, nullable=False)
    rate_kind: Mapped[str] = mapped_column(String(32), nullable=False, default="closing", server_default="closing")
    source_name: Mapped[str] = mapped_column(String(128), nullable=False)
    source_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    source_snapshot_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("source_snapshots.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    metadata_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class TcrResolution(Base):
    __tablename__ = "tcr_resolutions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    external_id: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    resolution_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    organization_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    organization_normalized: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    topic: Mapped[str | None] = mapped_column(String(255), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    pdf_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    source_snapshot_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("source_snapshots.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    metadata_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class SupplierAwardHistory(Base):
    __tablename__ = "supplier_award_history"
    __table_args__ = (
        UniqueConstraint("ocid", "award_id", "supplier_tax_id", name="uq_supplier_award_history_ocid_award_supplier"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    supplier_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("suppliers.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    supplier_tax_id: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    supplier_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    supplier_normalized_name: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    buyer_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    buyer_normalized_name: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    ocid: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    release_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    award_id: Mapped[str] = mapped_column(String(255), nullable=False)
    award_title: Mapped[str | None] = mapped_column(String(500), nullable=True)
    award_status: Mapped[str | None] = mapped_column(String(64), nullable=True)
    award_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    amount_currency: Mapped[str | None] = mapped_column(String(16), nullable=True)
    amount_uyu: Mapped[float | None] = mapped_column(Float, nullable=True)
    amount_uyu_rate_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    amount_calc_mode: Mapped[str | None] = mapped_column(String(64), nullable=True)
    source_system_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("source_systems.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    source_snapshot_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("source_snapshots.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    source_file_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    award_document_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    metadata_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
