"""arce ingestion foundation

Revision ID: 20260407_0002
Revises: 20260326_0001
Create Date: 2026-04-07 22:30:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260407_0002"
down_revision = "20260326_0001"
branch_labels = None
depends_on = None


ARCE_CURRENT_CALLS_SOURCE_ID = "2d5f0bcc-f756-4f82-b7c4-2f0c9d408a17"


def upgrade() -> None:
    op.create_table(
        "source_systems",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("base_url", sa.String(length=1000), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.UniqueConstraint("code", name="uq_source_systems_code"),
    )
    op.create_index("ix_source_systems_active", "source_systems", ["active"], unique=False)

    op.create_table(
        "source_snapshots",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("source_system_id", sa.Uuid(), sa.ForeignKey("source_systems.id", ondelete="CASCADE"), nullable=False),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("content_sha256", sa.String(length=64), nullable=False),
        sa.Column("payload_text", sa.Text(), nullable=False),
        sa.Column("payload_bytes", sa.Integer(), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.UniqueConstraint("content_sha256", name="uq_source_snapshots_content_sha256"),
    )
    op.create_index("ix_source_snapshots_source_system_id", "source_snapshots", ["source_system_id"], unique=False)

    op.create_table(
        "ingestion_runs",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("source_system_id", sa.Uuid(), sa.ForeignKey("source_systems.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source_snapshot_id", sa.Uuid(), sa.ForeignKey("source_snapshots.id", ondelete="SET NULL"), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("records_seen", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("records_written", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_summary", sa.Text(), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
    )
    op.create_index("ix_ingestion_runs_source_system_id", "ingestion_runs", ["source_system_id"], unique=False)
    op.create_index("ix_ingestion_runs_source_snapshot_id", "ingestion_runs", ["source_snapshot_id"], unique=False)

    op.create_table(
        "raw_records",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("source_system_id", sa.Uuid(), sa.ForeignKey("source_systems.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source_snapshot_id", sa.Uuid(), sa.ForeignKey("source_snapshots.id", ondelete="CASCADE"), nullable=False),
        sa.Column("record_type", sa.String(length=64), nullable=False),
        sa.Column("external_id", sa.String(length=128), nullable=False),
        sa.Column("content_sha256", sa.String(length=64), nullable=False),
        sa.Column("payload_text", sa.Text(), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
    )
    op.create_index("ix_raw_records_source_system_id", "raw_records", ["source_system_id"], unique=False)
    op.create_index("ix_raw_records_source_snapshot_id", "raw_records", ["source_snapshot_id"], unique=False)
    op.create_index("ix_raw_records_external_id", "raw_records", ["external_id"], unique=False)

    op.add_column("tenders", sa.Column("closing_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("tenders", sa.Column("procurement_method", sa.String(length=32), nullable=True))
    op.add_column("tenders", sa.Column("source_system_id", sa.Uuid(), nullable=True))
    op.add_column("tenders", sa.Column("source_snapshot_id", sa.Uuid(), nullable=True))
    op.add_column("tenders", sa.Column("source_record_id", sa.String(length=128), nullable=True))

    op.create_foreign_key(
        "fk_tenders_source_system_id",
        "tenders",
        "source_systems",
        ["source_system_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "fk_tenders_source_snapshot_id",
        "tenders",
        "source_snapshots",
        ["source_snapshot_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_tenders_closing_at", "tenders", ["closing_at"], unique=False)
    op.create_index("ix_tenders_source_system_id", "tenders", ["source_system_id"], unique=False)
    op.create_index("ix_tenders_source_record_id", "tenders", ["source_record_id"], unique=False)

    op.execute(
        sa.text(
            """
            INSERT INTO source_systems (id, code, name, base_url, active)
            VALUES (CAST(:id AS uuid), :code, :name, :base_url, true)
            """
        ).bindparams(
            id=ARCE_CURRENT_CALLS_SOURCE_ID,
            code="arce_current_calls",
            name="ARCE current calls",
            base_url="https://www.comprasestatales.gub.uy/comprasenlinea/jboss/generarReporte",
        )
    )


def downgrade() -> None:
    op.drop_index("ix_tenders_source_record_id", table_name="tenders")
    op.drop_index("ix_tenders_source_system_id", table_name="tenders")
    op.drop_index("ix_tenders_closing_at", table_name="tenders")
    op.drop_constraint("fk_tenders_source_snapshot_id", "tenders", type_="foreignkey")
    op.drop_constraint("fk_tenders_source_system_id", "tenders", type_="foreignkey")
    op.drop_column("tenders", "source_record_id")
    op.drop_column("tenders", "source_snapshot_id")
    op.drop_column("tenders", "source_system_id")
    op.drop_column("tenders", "procurement_method")
    op.drop_column("tenders", "closing_at")

    op.drop_index("ix_raw_records_external_id", table_name="raw_records")
    op.drop_index("ix_raw_records_source_snapshot_id", table_name="raw_records")
    op.drop_index("ix_raw_records_source_system_id", table_name="raw_records")
    op.drop_table("raw_records")

    op.drop_index("ix_ingestion_runs_source_snapshot_id", table_name="ingestion_runs")
    op.drop_index("ix_ingestion_runs_source_system_id", table_name="ingestion_runs")
    op.drop_table("ingestion_runs")

    op.drop_index("ix_source_snapshots_source_system_id", table_name="source_snapshots")
    op.drop_table("source_snapshots")

    op.drop_index("ix_source_systems_active", table_name="source_systems")
    op.drop_table("source_systems")
