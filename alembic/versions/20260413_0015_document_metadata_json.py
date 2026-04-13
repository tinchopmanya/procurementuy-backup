"""document metadata json

Revision ID: 20260413_0015
Revises: 20260412_0014
Create Date: 2026-04-13 02:40:00.000000
"""

from alembic import op
import sqlalchemy as sa


revision = "20260413_0015"
down_revision = "20260412_0014"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("documents", sa.Column("metadata_json", sa.JSON(), nullable=False, server_default=sa.text("'{}'")))
    op.add_column("document_page_text", sa.Column("metadata_json", sa.JSON(), nullable=False, server_default=sa.text("'{}'")))


def downgrade() -> None:
    op.drop_column("document_page_text", "metadata_json")
    op.drop_column("documents", "metadata_json")
