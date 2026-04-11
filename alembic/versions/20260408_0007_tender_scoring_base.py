"""tender scoring base

Revision ID: 20260408_0007
Revises: 20260408_0006
Create Date: 2026-04-08 03:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260408_0007"
down_revision = "20260408_0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tender_scores",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("tender_id", sa.Uuid(), sa.ForeignKey("tenders.id", ondelete="CASCADE"), nullable=False),
        sa.Column("scorer_name", sa.String(length=128), nullable=False),
        sa.Column("opportunity_score", sa.Float(), nullable=False),
        sa.Column("opportunity_bucket", sa.String(length=32), nullable=False),
        sa.Column("risk_score", sa.Float(), nullable=False),
        sa.Column("risk_bucket", sa.String(length=32), nullable=False),
        sa.Column("reasons_json", sa.JSON(), nullable=False),
        sa.Column("scored_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.UniqueConstraint("tender_id", name="uq_tender_scores_tender_id"),
    )
    op.create_index("ix_tender_scores_tender_id", "tender_scores", ["tender_id"], unique=False)
    op.create_index("ix_tender_scores_opportunity_bucket", "tender_scores", ["opportunity_bucket"], unique=False)
    op.create_index("ix_tender_scores_risk_bucket", "tender_scores", ["risk_bucket"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_tender_scores_risk_bucket", table_name="tender_scores")
    op.drop_index("ix_tender_scores_opportunity_bucket", table_name="tender_scores")
    op.drop_index("ix_tender_scores_tender_id", table_name="tender_scores")
    op.drop_table("tender_scores")
