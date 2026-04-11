"""structured extraction base

Revision ID: 20260408_0005
Revises: 20260408_0004
Create Date: 2026-04-08 01:10:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260408_0005"
down_revision = "20260408_0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "extraction_runs",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("extractor_name", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("documents_seen", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("facts_written", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_summary", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
    )
    op.create_index("ix_extraction_runs_extractor_name", "extraction_runs", ["extractor_name"], unique=False)

    op.create_table(
        "extracted_facts",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("extraction_run_id", sa.Uuid(), sa.ForeignKey("extraction_runs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("document_id", sa.Uuid(), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("fact_name", sa.String(length=64), nullable=False),
        sa.Column("fact_value", sa.Text(), nullable=False),
        sa.Column("source_snippet", sa.Text(), nullable=False),
        sa.Column("page_from", sa.Integer(), nullable=False),
        sa.Column("page_to", sa.Integer(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("extractor_name", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.UniqueConstraint("document_id", "fact_name", "extractor_name", name="uq_extracted_facts_document_fact_extractor"),
    )
    op.create_index("ix_extracted_facts_extraction_run_id", "extracted_facts", ["extraction_run_id"], unique=False)
    op.create_index("ix_extracted_facts_document_id", "extracted_facts", ["document_id"], unique=False)
    op.create_index("ix_extracted_facts_fact_name", "extracted_facts", ["fact_name"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_extracted_facts_fact_name", table_name="extracted_facts")
    op.drop_index("ix_extracted_facts_document_id", table_name="extracted_facts")
    op.drop_index("ix_extracted_facts_extraction_run_id", table_name="extracted_facts")
    op.drop_table("extracted_facts")
    op.drop_index("ix_extraction_runs_extractor_name", table_name="extraction_runs")
    op.drop_table("extraction_runs")
