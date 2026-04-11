"""workflow task base

Revision ID: 20260408_0009
Revises: 20260408_0008
Create Date: 2026-04-08 04:25:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260408_0009"
down_revision = "20260408_0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "workflow_tasks",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("tender_id", sa.Uuid(), sa.ForeignKey("tenders.id", ondelete="CASCADE"), nullable=False),
        sa.Column("alert_id", sa.Uuid(), sa.ForeignKey("alerts.id", ondelete="SET NULL"), nullable=True),
        sa.Column("task_type", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="open"),
        sa.Column("payload_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("tender_id", "task_type", name="uq_workflow_tasks_tender_task_type"),
    )
    op.create_index("ix_workflow_tasks_tender_id", "workflow_tasks", ["tender_id"], unique=False)
    op.create_index("ix_workflow_tasks_alert_id", "workflow_tasks", ["alert_id"], unique=False)
    op.create_index("ix_workflow_tasks_status", "workflow_tasks", ["status"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_workflow_tasks_status", table_name="workflow_tasks")
    op.drop_index("ix_workflow_tasks_alert_id", table_name="workflow_tasks")
    op.drop_index("ix_workflow_tasks_tender_id", table_name="workflow_tasks")
    op.drop_table("workflow_tasks")
