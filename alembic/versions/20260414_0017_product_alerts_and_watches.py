"""product alerts and watches persistence

Revision ID: 20260414_0017
Revises: 20260413_0016
Create Date: 2026-04-14 10:00:00.000000
"""

from alembic import op
import sqlalchemy as sa


revision = "20260414_0017"
down_revision = "20260413_0016"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "saved_searches",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("workspace_member_id", sa.Uuid(), nullable=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("filter_config_json", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["workspace_member_id"], ["workspace_members.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_saved_searches_workspace_id"), "saved_searches", ["workspace_id"], unique=False)
    op.create_index(
        op.f("ix_saved_searches_workspace_member_id"),
        "saved_searches",
        ["workspace_member_id"],
        unique=False,
    )

    op.create_table(
        "alert_profiles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("workspace_member_id", sa.Uuid(), nullable=True),
        sa.Column("saved_search_id", sa.Uuid(), nullable=False),
        sa.Column("notify_on_new", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("frequency", sa.String(length=32), nullable=False, server_default="daily"),
        sa.Column("channels_json", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["workspace_member_id"], ["workspace_members.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["saved_search_id"], ["saved_searches.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("saved_search_id", name="uq_alert_profile_saved_search"),
    )
    op.create_index(op.f("ix_alert_profiles_workspace_id"), "alert_profiles", ["workspace_id"], unique=False)
    op.create_index(
        op.f("ix_alert_profiles_workspace_member_id"),
        "alert_profiles",
        ["workspace_member_id"],
        unique=False,
    )
    op.create_index(op.f("ix_alert_profiles_saved_search_id"), "alert_profiles", ["saved_search_id"], unique=False)

    op.create_table(
        "tender_watches",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("workspace_member_id", sa.Uuid(), nullable=True),
        sa.Column("tender_external_id", sa.String(length=255), nullable=False),
        sa.Column("tender_title", sa.String(length=500), nullable=True),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["workspace_member_id"], ["workspace_members.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("workspace_id", "tender_external_id", name="uq_tender_watch_workspace_tender"),
    )
    op.create_index(op.f("ix_tender_watches_workspace_id"), "tender_watches", ["workspace_id"], unique=False)
    op.create_index(
        op.f("ix_tender_watches_workspace_member_id"),
        "tender_watches",
        ["workspace_member_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_tender_watches_workspace_member_id"), table_name="tender_watches")
    op.drop_index(op.f("ix_tender_watches_workspace_id"), table_name="tender_watches")
    op.drop_table("tender_watches")
    op.drop_index(op.f("ix_alert_profiles_saved_search_id"), table_name="alert_profiles")
    op.drop_index(op.f("ix_alert_profiles_workspace_member_id"), table_name="alert_profiles")
    op.drop_index(op.f("ix_alert_profiles_workspace_id"), table_name="alert_profiles")
    op.drop_table("alert_profiles")
    op.drop_index(op.f("ix_saved_searches_workspace_member_id"), table_name="saved_searches")
    op.drop_index(op.f("ix_saved_searches_workspace_id"), table_name="saved_searches")
    op.drop_table("saved_searches")
