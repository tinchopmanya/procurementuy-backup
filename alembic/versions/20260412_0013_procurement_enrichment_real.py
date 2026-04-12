"""procurement enrichment real

Revision ID: 20260412_0013
Revises: 20260411_0012
Create Date: 2026-04-12 12:10:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260412_0013"
down_revision = "20260411_0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "suppliers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tax_id", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=True),
        sa.Column("normalized_name", sa.String(length=255), nullable=True),
        sa.Column("identity_source", sa.String(length=64), nullable=True),
        sa.Column("rupe_status", sa.String(length=64), nullable=True),
        sa.Column("rupe_country", sa.String(length=128), nullable=True),
        sa.Column("rupe_address", sa.Text(), nullable=True),
        sa.Column("rupe_locality", sa.String(length=255), nullable=True),
        sa.Column("rupe_department", sa.String(length=255), nullable=True),
        sa.Column("rupe_snapshot_id", sa.Uuid(), nullable=True),
        sa.Column("rupe_raw_record_id", sa.Uuid(), nullable=True),
        sa.Column("rupe_updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rupe_metadata_json", sa.JSON(), nullable=False),
        sa.Column("dgi_cert_status", sa.String(length=64), nullable=True),
        sa.Column("dgi_cert_issue_date", sa.Date(), nullable=True),
        sa.Column("dgi_cert_expiry_date", sa.Date(), nullable=True),
        sa.Column("dgi_denomination", sa.String(length=255), nullable=True),
        sa.Column("dgi_fiscal_address", sa.Text(), nullable=True),
        sa.Column("dgi_checked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_activity_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["rupe_raw_record_id"], ["raw_records.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["rupe_snapshot_id"], ["source_snapshots.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tax_id"),
    )
    op.create_index("ix_suppliers_tax_id", "suppliers", ["tax_id"], unique=True)
    op.create_index("ix_suppliers_normalized_name", "suppliers", ["normalized_name"], unique=False)
    op.create_index("ix_suppliers_rupe_snapshot_id", "suppliers", ["rupe_snapshot_id"], unique=False)
    op.create_index("ix_suppliers_rupe_raw_record_id", "suppliers", ["rupe_raw_record_id"], unique=False)

    op.create_table(
        "dgi_certificate_checks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("supplier_id", sa.Uuid(), nullable=True),
        sa.Column("tax_id", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=64), nullable=False),
        sa.Column("issue_date", sa.Date(), nullable=True),
        sa.Column("expiry_date", sa.Date(), nullable=True),
        sa.Column("denomination", sa.String(length=255), nullable=True),
        sa.Column("fiscal_address", sa.Text(), nullable=True),
        sa.Column("checked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("query_mode", sa.String(length=64), nullable=False, server_default="live_soap"),
        sa.Column("source_url", sa.String(length=1000), nullable=True),
        sa.Column("response_payload", sa.Text(), nullable=True),
        sa.Column("error_detail", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["supplier_id"], ["suppliers.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_dgi_certificate_checks_supplier_id", "dgi_certificate_checks", ["supplier_id"], unique=False)
    op.create_index("ix_dgi_certificate_checks_tax_id", "dgi_certificate_checks", ["tax_id"], unique=False)

    op.create_table(
        "fx_rates",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("rate_date", sa.Date(), nullable=False),
        sa.Column("currency_code", sa.String(length=16), nullable=False),
        sa.Column("rate_to_uyu", sa.Float(), nullable=False),
        sa.Column("rate_kind", sa.String(length=32), nullable=False, server_default="closing"),
        sa.Column("source_name", sa.String(length=128), nullable=False),
        sa.Column("source_url", sa.String(length=1000), nullable=True),
        sa.Column("source_snapshot_id", sa.Uuid(), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["source_snapshot_id"], ["source_snapshots.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("rate_date", "currency_code", "rate_kind", name="uq_fx_rates_date_currency_kind"),
    )
    op.create_index("ix_fx_rates_rate_date", "fx_rates", ["rate_date"], unique=False)
    op.create_index("ix_fx_rates_currency_code", "fx_rates", ["currency_code"], unique=False)
    op.create_index("ix_fx_rates_source_snapshot_id", "fx_rates", ["source_snapshot_id"], unique=False)

    op.create_table(
        "tcr_resolutions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("external_id", sa.String(length=64), nullable=False),
        sa.Column("resolution_date", sa.Date(), nullable=True),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("organization_name", sa.String(length=255), nullable=True),
        sa.Column("organization_normalized", sa.String(length=255), nullable=True),
        sa.Column("topic", sa.String(length=255), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("source_url", sa.String(length=1000), nullable=False),
        sa.Column("pdf_url", sa.String(length=1000), nullable=True),
        sa.Column("source_snapshot_id", sa.Uuid(), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["source_snapshot_id"], ["source_snapshots.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("external_id"),
    )
    op.create_index("ix_tcr_resolutions_external_id", "tcr_resolutions", ["external_id"], unique=True)
    op.create_index("ix_tcr_resolutions_resolution_date", "tcr_resolutions", ["resolution_date"], unique=False)
    op.create_index("ix_tcr_resolutions_organization_normalized", "tcr_resolutions", ["organization_normalized"], unique=False)
    op.create_index("ix_tcr_resolutions_source_snapshot_id", "tcr_resolutions", ["source_snapshot_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_tcr_resolutions_source_snapshot_id", table_name="tcr_resolutions")
    op.drop_index("ix_tcr_resolutions_organization_normalized", table_name="tcr_resolutions")
    op.drop_index("ix_tcr_resolutions_resolution_date", table_name="tcr_resolutions")
    op.drop_index("ix_tcr_resolutions_external_id", table_name="tcr_resolutions")
    op.drop_table("tcr_resolutions")

    op.drop_index("ix_fx_rates_source_snapshot_id", table_name="fx_rates")
    op.drop_index("ix_fx_rates_currency_code", table_name="fx_rates")
    op.drop_index("ix_fx_rates_rate_date", table_name="fx_rates")
    op.drop_table("fx_rates")

    op.drop_index("ix_suppliers_rupe_raw_record_id", table_name="suppliers")
    op.drop_index("ix_suppliers_rupe_snapshot_id", table_name="suppliers")
    op.drop_index("ix_suppliers_normalized_name", table_name="suppliers")
    op.drop_index("ix_suppliers_tax_id", table_name="suppliers")
    op.drop_table("suppliers")

    op.drop_index("ix_dgi_certificate_checks_tax_id", table_name="dgi_certificate_checks")
    op.drop_index("ix_dgi_certificate_checks_supplier_id", table_name="dgi_certificate_checks")
    op.drop_table("dgi_certificate_checks")
