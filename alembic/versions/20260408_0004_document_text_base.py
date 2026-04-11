"""document text base

Revision ID: 20260408_0004
Revises: 20260407_0003
Create Date: 2026-04-08 00:20:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260408_0004"
down_revision = "20260407_0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("documents", sa.Column("text_extraction_status", sa.String(length=32), nullable=True))
    op.add_column("documents", sa.Column("text_extracted_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("documents", sa.Column("text_extraction_error", sa.Text(), nullable=True))
    op.execute("UPDATE documents SET text_extraction_status = 'pending' WHERE text_extraction_status IS NULL")
    op.alter_column("documents", "text_extraction_status", nullable=False)
    op.create_index("ix_documents_text_extraction_status", "documents", ["text_extraction_status"], unique=False)

    op.create_table(
        "document_page_text",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("document_id", sa.Uuid(), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=False),
        sa.Column("text_content", sa.Text(), nullable=False),
        sa.Column("extraction_method", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.UniqueConstraint("document_id", "page_number", name="uq_document_page_text_document_page"),
    )
    op.create_index("ix_document_page_text_document_id", "document_page_text", ["document_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_document_page_text_document_id", table_name="document_page_text")
    op.drop_table("document_page_text")
    op.drop_index("ix_documents_text_extraction_status", table_name="documents")
    op.drop_column("documents", "text_extraction_error")
    op.drop_column("documents", "text_extracted_at")
    op.drop_column("documents", "text_extraction_status")
