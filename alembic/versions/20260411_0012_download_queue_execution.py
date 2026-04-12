"""download queue execution

Revision ID: 20260411_0012
Revises: 20260411_0011
Create Date: 2026-04-11 13:20:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260411_0012"
down_revision = "20260411_0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("download_decision", sa.Column("queue_status", sa.String(length=32), nullable=False, server_default="pending"))
    op.add_column("download_decision", sa.Column("queue_status_updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
    op.add_column("download_decision", sa.Column("execution_fingerprint", sa.String(length=128), nullable=True))
    op.add_column("download_decision", sa.Column("claimed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("download_decision", sa.Column("claimed_by", sa.String(length=128), nullable=True))
    op.add_column("download_decision", sa.Column("last_run_id", sa.Uuid(), nullable=True))
    op.add_column("download_decision", sa.Column("last_run_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("download_decision", sa.Column("last_run_status", sa.String(length=32), nullable=True))

    op.add_column("download_run", sa.Column("decision_id", sa.Uuid(), nullable=True))
    op.add_column("download_run", sa.Column("result_status", sa.String(length=32), nullable=True))
    op.add_column("download_run", sa.Column("worker_name", sa.String(length=128), nullable=True))
    op.create_index("ix_download_run_decision_id", "download_run", ["decision_id"], unique=False)
    op.create_foreign_key(
        "fk_download_run_decision_id_download_decision",
        "download_run",
        "download_decision",
        ["decision_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.execute(
        """
        UPDATE download_decision
        SET queue_status =
            CASE
                WHEN decision = 'download_now' THEN 'pending'
                WHEN decision IN ('priorizable_large', 'sample_only') THEN 'deferred'
                ELSE 'blocked'
            END,
            queue_status_updated_at = COALESCE(decided_at, CURRENT_TIMESTAMP),
            last_run_status = NULL
        """
    )
    op.execute(
        """
        UPDATE download_run
        SET status =
            CASE
                WHEN status IN ('planned', 'pending', 'running', 'completed', 'failed', 'partial', 'blocked', 'deferred') THEN status
                WHEN status IN ('downloaded', 'unchanged', 'sample_only', 'skipped') THEN 'completed'
                WHEN status IN ('blocked_by_policy', 'rejected') THEN 'blocked'
                WHEN status IN ('deferred_large_file') THEN 'deferred'
                WHEN status IN ('timeout') THEN 'failed'
                ELSE 'failed'
            END,
            result_status =
            CASE
                WHEN result_status IS NOT NULL THEN result_status
                ELSE status
            END
        """
    )

    op.alter_column("download_decision", "queue_status", server_default=None)
    op.alter_column("download_decision", "queue_status_updated_at", server_default=None)


def downgrade() -> None:
    op.drop_constraint("fk_download_run_decision_id_download_decision", "download_run", type_="foreignkey")
    op.drop_index("ix_download_run_decision_id", table_name="download_run")
    op.drop_column("download_run", "worker_name")
    op.drop_column("download_run", "result_status")
    op.drop_column("download_run", "decision_id")

    op.drop_column("download_decision", "last_run_status")
    op.drop_column("download_decision", "last_run_at")
    op.drop_column("download_decision", "last_run_id")
    op.drop_column("download_decision", "claimed_by")
    op.drop_column("download_decision", "claimed_at")
    op.drop_column("download_decision", "execution_fingerprint")
    op.drop_column("download_decision", "queue_status_updated_at")
    op.drop_column("download_decision", "queue_status")
