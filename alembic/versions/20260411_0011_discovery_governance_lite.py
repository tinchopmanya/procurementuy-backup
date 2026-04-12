"""discovery governance lite

Revision ID: 20260411_0011
Revises: 20260409_0010
Create Date: 2026-04-11 12:20:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260411_0011"
down_revision = "20260409_0010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "dataset_catalog",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("source_system_id", sa.Uuid(), nullable=True),
        sa.Column("dataset_key", sa.String(length=128), nullable=False),
        sa.Column("country_code", sa.String(length=16), nullable=False, server_default="uy"),
        sa.Column("vertical_code", sa.String(length=64), nullable=False),
        sa.Column("candidate_vertical", sa.String(length=64), nullable=False),
        sa.Column("owner_name", sa.String(length=255), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("homepage_url", sa.String(length=1000), nullable=False),
        sa.Column("access_mode", sa.String(length=32), nullable=False, server_default="catalog"),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("metadata_json", sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["source_system_id"], ["source_systems.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("dataset_key", name="uq_dataset_catalog_dataset_key"),
    )
    op.create_index("ix_dataset_catalog_source_system_id", "dataset_catalog", ["source_system_id"], unique=False)

    op.create_table(
        "dataset_resource",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("dataset_catalog_id", sa.Uuid(), nullable=False),
        sa.Column("resource_key", sa.String(length=128), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("resource_url", sa.String(length=1000), nullable=False),
        sa.Column("format_hint", sa.String(length=32), nullable=True),
        sa.Column("content_type", sa.String(length=255), nullable=True),
        sa.Column("size_bytes", sa.Integer(), nullable=True),
        sa.Column("etag", sa.String(length=255), nullable=True),
        sa.Column("last_modified", sa.String(length=255), nullable=True),
        sa.Column("probe_status", sa.String(length=32), nullable=False, server_default="pending"),
        sa.Column("availability_status", sa.String(length=32), nullable=False, server_default="unknown"),
        sa.Column("probe_error", sa.Text(), nullable=True),
        sa.Column("discovered_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("probed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("metadata_json", sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["dataset_catalog_id"], ["dataset_catalog.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("resource_key", name="uq_dataset_resource_resource_key"),
    )
    op.create_index("ix_dataset_resource_dataset_catalog_id", "dataset_resource", ["dataset_catalog_id"], unique=False)

    op.create_table(
        "resource_priority_score",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("resource_id", sa.Uuid(), nullable=False),
        sa.Column("vertical_relevance", sa.Numeric(precision=5, scale=2), nullable=False, server_default="0"),
        sa.Column("source_quality", sa.Numeric(precision=5, scale=2), nullable=False, server_default="0"),
        sa.Column("freshness", sa.Numeric(precision=5, scale=2), nullable=False, server_default="0"),
        sa.Column("joinability", sa.Numeric(precision=5, scale=2), nullable=False, server_default="0"),
        sa.Column("structural_richness", sa.Numeric(precision=5, scale=2), nullable=False, server_default="0"),
        sa.Column("size_efficiency", sa.Numeric(precision=5, scale=2), nullable=False, server_default="0"),
        sa.Column("total_score", sa.Numeric(precision=6, scale=2), nullable=False, server_default="0"),
        sa.Column("weights_json", sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("rationale", sa.Text(), nullable=True),
        sa.Column("scored_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["resource_id"], ["dataset_resource.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("resource_id", name="uq_resource_priority_score_resource_id"),
    )
    op.create_index("ix_resource_priority_score_resource_id", "resource_priority_score", ["resource_id"], unique=True)

    op.create_table(
        "download_decision",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("resource_id", sa.Uuid(), nullable=False),
        sa.Column("decision", sa.String(length=32), nullable=False),
        sa.Column("decision_reason", sa.Text(), nullable=False),
        sa.Column("policy_name", sa.String(length=64), nullable=False, server_default="governance_lite_v1"),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["resource_id"], ["dataset_resource.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("resource_id", name="uq_download_decision_resource_id"),
    )
    op.create_index("ix_download_decision_resource_id", "download_decision", ["resource_id"], unique=True)

    op.create_table(
        "download_run",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("resource_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="planned"),
        sa.Column("decision_snapshot", sa.String(length=32), nullable=True),
        sa.Column("bytes_downloaded", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_summary", sa.Text(), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["resource_id"], ["dataset_resource.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_download_run_resource_id", "download_run", ["resource_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_download_run_resource_id", table_name="download_run")
    op.drop_table("download_run")
    op.drop_index("ix_download_decision_resource_id", table_name="download_decision")
    op.drop_table("download_decision")
    op.drop_index("ix_resource_priority_score_resource_id", table_name="resource_priority_score")
    op.drop_table("resource_priority_score")
    op.drop_index("ix_dataset_resource_dataset_catalog_id", table_name="dataset_resource")
    op.drop_table("dataset_resource")
    op.drop_index("ix_dataset_catalog_source_system_id", table_name="dataset_catalog")
    op.drop_table("dataset_catalog")
