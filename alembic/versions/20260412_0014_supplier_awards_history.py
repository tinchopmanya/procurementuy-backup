"""supplier awards history

Revision ID: 20260412_0014
Revises: 20260412_0013
Create Date: 2026-04-12 16:20:00.000000
"""

from alembic import op
import sqlalchemy as sa


revision = "20260412_0014"
down_revision = "20260412_0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "supplier_award_history",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("supplier_id", sa.Uuid(), nullable=True),
        sa.Column("supplier_tax_id", sa.String(length=32), nullable=False),
        sa.Column("supplier_name", sa.String(length=255), nullable=True),
        sa.Column("supplier_normalized_name", sa.String(length=255), nullable=True),
        sa.Column("buyer_name", sa.String(length=255), nullable=True),
        sa.Column("buyer_normalized_name", sa.String(length=255), nullable=True),
        sa.Column("ocid", sa.String(length=128), nullable=False),
        sa.Column("release_id", sa.String(length=255), nullable=True),
        sa.Column("award_id", sa.String(length=255), nullable=False),
        sa.Column("award_title", sa.String(length=500), nullable=True),
        sa.Column("award_status", sa.String(length=64), nullable=True),
        sa.Column("award_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("amount", sa.Float(), nullable=True),
        sa.Column("amount_currency", sa.String(length=16), nullable=True),
        sa.Column("amount_uyu", sa.Float(), nullable=True),
        sa.Column("amount_uyu_rate_date", sa.Date(), nullable=True),
        sa.Column("amount_calc_mode", sa.String(length=64), nullable=True),
        sa.Column("source_system_id", sa.Uuid(), nullable=True),
        sa.Column("source_snapshot_id", sa.Uuid(), nullable=True),
        sa.Column("source_file_name", sa.String(length=255), nullable=True),
        sa.Column("source_url", sa.String(length=1000), nullable=True),
        sa.Column("award_document_url", sa.String(length=1000), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["source_snapshot_id"], ["source_snapshots.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["source_system_id"], ["source_systems.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["supplier_id"], ["suppliers.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("ocid", "award_id", "supplier_tax_id", name="uq_supplier_award_history_ocid_award_supplier"),
    )
    op.create_index("ix_supplier_award_history_supplier_id", "supplier_award_history", ["supplier_id"], unique=False)
    op.create_index("ix_supplier_award_history_supplier_tax_id", "supplier_award_history", ["supplier_tax_id"], unique=False)
    op.create_index("ix_supplier_award_history_supplier_normalized_name", "supplier_award_history", ["supplier_normalized_name"], unique=False)
    op.create_index("ix_supplier_award_history_buyer_normalized_name", "supplier_award_history", ["buyer_normalized_name"], unique=False)
    op.create_index("ix_supplier_award_history_ocid", "supplier_award_history", ["ocid"], unique=False)
    op.create_index("ix_supplier_award_history_award_date", "supplier_award_history", ["award_date"], unique=False)
    op.create_index("ix_supplier_award_history_source_system_id", "supplier_award_history", ["source_system_id"], unique=False)
    op.create_index("ix_supplier_award_history_source_snapshot_id", "supplier_award_history", ["source_snapshot_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_supplier_award_history_source_snapshot_id", table_name="supplier_award_history")
    op.drop_index("ix_supplier_award_history_source_system_id", table_name="supplier_award_history")
    op.drop_index("ix_supplier_award_history_award_date", table_name="supplier_award_history")
    op.drop_index("ix_supplier_award_history_ocid", table_name="supplier_award_history")
    op.drop_index("ix_supplier_award_history_buyer_normalized_name", table_name="supplier_award_history")
    op.drop_index("ix_supplier_award_history_supplier_normalized_name", table_name="supplier_award_history")
    op.drop_index("ix_supplier_award_history_supplier_tax_id", table_name="supplier_award_history")
    op.drop_index("ix_supplier_award_history_supplier_id", table_name="supplier_award_history")
    op.drop_table("supplier_award_history")
