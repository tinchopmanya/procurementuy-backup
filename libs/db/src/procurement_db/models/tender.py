import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from procurement_db.base import Base


class Tender(Base):
    __tablename__ = "tenders"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    external_id: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft", index=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closing_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    procurement_method: Mapped[str | None] = mapped_column(String(32), nullable=True)
    source_system_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("source_systems.id", ondelete="SET NULL"),
        nullable=True,
    )
    source_snapshot_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("source_snapshots.id", ondelete="SET NULL"),
        nullable=True,
    )
    source_record_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    buyer_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    buyer: Mapped["Organization | None"] = relationship(back_populates="tenders")
    alerts: Mapped[list["Alert"]] = relationship(back_populates="tender", cascade="all, delete-orphan")
    documents: Mapped[list["Document"]] = relationship(back_populates="tender", cascade="all, delete-orphan")
    workflow_tasks: Mapped[list["WorkflowTask"]] = relationship(back_populates="tender", cascade="all, delete-orphan")
    score: Mapped["TenderScore | None"] = relationship(back_populates="tender", cascade="all, delete-orphan")
    source_system: Mapped["SourceSystem | None"] = relationship(back_populates="tenders")
    source_snapshot: Mapped["SourceSnapshot | None"] = relationship(back_populates="tenders")
