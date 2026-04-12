import uuid
from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, Numeric, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from procurement_db.base import Base


class DatasetCatalog(Base):
    __tablename__ = "dataset_catalog"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    source_system_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("source_systems.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    dataset_key: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    country_code: Mapped[str] = mapped_column(String(16), nullable=False, default="uy", server_default="uy")
    vertical_code: Mapped[str] = mapped_column(String(64), nullable=False)
    candidate_vertical: Mapped[str] = mapped_column(String(64), nullable=False)
    owner_name: Mapped[str] = mapped_column(String(255), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    homepage_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    access_mode: Mapped[str] = mapped_column(String(32), nullable=False, default="catalog", server_default="catalog")
    active: Mapped[bool] = mapped_column(nullable=False, default=True, server_default="true")
    metadata_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    source_system: Mapped["SourceSystem | None"] = relationship()
    resources: Mapped[list["DatasetResource"]] = relationship(back_populates="dataset", cascade="all, delete-orphan")


class DatasetResource(Base):
    __tablename__ = "dataset_resource"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    dataset_catalog_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("dataset_catalog.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    resource_key: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    resource_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    format_hint: Mapped[str | None] = mapped_column(String(32), nullable=True)
    content_type: Mapped[str | None] = mapped_column(String(255), nullable=True)
    size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    etag: Mapped[str | None] = mapped_column(String(255), nullable=True)
    last_modified: Mapped[str | None] = mapped_column(String(255), nullable=True)
    probe_status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending", server_default="pending")
    availability_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unknown", server_default="unknown")
    probe_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    discovered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    probed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    active: Mapped[bool] = mapped_column(nullable=False, default=True, server_default="true")
    metadata_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    dataset: Mapped["DatasetCatalog"] = relationship(back_populates="resources")
    priority_score: Mapped["ResourcePriorityScore | None"] = relationship(back_populates="resource", cascade="all, delete-orphan")
    download_decision: Mapped["DownloadDecision | None"] = relationship(back_populates="resource", cascade="all, delete-orphan")
    download_runs: Mapped[list["DownloadRun"]] = relationship(back_populates="resource", cascade="all, delete-orphan")


class ResourcePriorityScore(Base):
    __tablename__ = "resource_priority_score"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    resource_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("dataset_resource.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    vertical_relevance: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False, default=0)
    source_quality: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False, default=0)
    freshness: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False, default=0)
    joinability: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False, default=0)
    structural_richness: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False, default=0)
    size_efficiency: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False, default=0)
    total_score: Mapped[float] = mapped_column(Numeric(6, 2), nullable=False, default=0)
    weights_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    scored_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    resource: Mapped["DatasetResource"] = relationship(back_populates="priority_score")


class DownloadDecision(Base):
    __tablename__ = "download_decision"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    resource_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("dataset_resource.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    decision_reason: Mapped[str] = mapped_column(Text, nullable=False)
    policy_name: Mapped[str] = mapped_column(String(64), nullable=False, default="governance_lite_v1")
    queue_status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending", server_default="pending")
    queue_status_updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    execution_fingerprint: Mapped[str | None] = mapped_column(String(128), nullable=True)
    claimed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    claimed_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    last_run_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_run_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    decided_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    metadata_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    resource: Mapped["DatasetResource"] = relationship(back_populates="download_decision")


class DownloadRun(Base):
    __tablename__ = "download_run"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    resource_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("dataset_resource.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    decision_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("download_decision.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending", server_default="pending")
    result_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    decision_snapshot: Mapped[str | None] = mapped_column(String(32), nullable=True)
    worker_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    bytes_downloaded: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    error_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    resource: Mapped["DatasetResource"] = relationship(back_populates="download_runs")
