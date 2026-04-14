"""document segments structured layer

Revision ID: 20260414_0018
Revises: 20260414_0017
Create Date: 2026-04-14 18:00:00.000000
"""

from alembic import op
import sqlalchemy as sa


revision = "20260414_0018"
down_revision = "20260414_0017"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "document_segments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("page_from", sa.Integer(), nullable=False),
        sa.Column("page_to", sa.Integer(), nullable=False),
        sa.Column("segment_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("segment_type", sa.String(length=64), nullable=False),
        sa.Column("section_label", sa.String(length=255), nullable=True),
        sa.Column("text_content", sa.Text(), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_document_segments_document_id"), "document_segments", ["document_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_document_segments_document_id"), table_name="document_segments")
    op.drop_table("document_segments")
