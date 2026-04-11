"""extracted fact normalization

Revision ID: 20260408_0006
Revises: 20260408_0005
Create Date: 2026-04-08 02:05:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260408_0006"
down_revision = "20260408_0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("extracted_facts", sa.Column("fact_value_text", sa.Text(), nullable=True))
    op.add_column("extracted_facts", sa.Column("fact_value_num", sa.Float(), nullable=True))
    op.add_column("extracted_facts", sa.Column("unit", sa.String(length=32), nullable=True))
    op.execute("UPDATE extracted_facts SET fact_value_text = fact_value WHERE fact_value_text IS NULL")


def downgrade() -> None:
    op.drop_column("extracted_facts", "unit")
    op.drop_column("extracted_facts", "fact_value_num")
    op.drop_column("extracted_facts", "fact_value_text")
