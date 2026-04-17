"""identity v3.1 block 1 additive foundation

Revision ID: 20260417_0019
Revises: 20260414_0018
Create Date: 2026-04-17 00:00:00.000000
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op


revision = "20260417_0019"
down_revision = "20260414_0018"
branch_labels = None
depends_on = None


SCHEME_SEED_ROWS = [
    {
        "code": "rut_uy",
        "label": "RUT Uruguay",
        "country_code": "UY",
        "normalizer_key": "rut_uy",
        "description": "Identificador tributario uruguayo normalizado a 12 digitos.",
        "is_active": True,
        "metadata_json": "{}",
    },
    {
        "code": "rupe_uy",
        "label": "RUPE Uruguay",
        "country_code": "UY",
        "normalizer_key": "generic",
        "description": "Identificador o referencia de proveedor RUPE.",
        "is_active": True,
        "metadata_json": "{}",
    },
    {
        "code": "cuit_ar",
        "label": "CUIT Argentina",
        "country_code": "AR",
        "normalizer_key": "generic",
        "description": "Identificador tributario argentino.",
        "is_active": True,
        "metadata_json": "{}",
    },
    {
        "code": "ruc_pe",
        "label": "RUC Peru",
        "country_code": "PE",
        "normalizer_key": "generic",
        "description": "Identificador tributario peruano.",
        "is_active": True,
        "metadata_json": "{}",
    },
    {
        "code": "opencorporates",
        "label": "OpenCorporates",
        "country_code": None,
        "normalizer_key": "generic",
        "description": "Identificador de entidad externa OpenCorporates.",
        "is_active": True,
        "metadata_json": "{}",
    },
    {
        "code": "ocid_supplier",
        "label": "OCDS Supplier",
        "country_code": None,
        "normalizer_key": "generic",
        "description": "Identificador supplier-side proveniente de OCDS.",
        "is_active": True,
        "metadata_json": "{}",
    },
]


def upgrade() -> None:
    op.create_table(
        "identifier_scheme_catalog",
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("label", sa.String(length=255), nullable=False),
        sa.Column("country_code", sa.String(length=8), nullable=True),
        sa.Column("normalizer_key", sa.String(length=64), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("code"),
    )
    op.create_table(
        "entity",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("entity_type", sa.String(length=64), nullable=False, server_default="supplier"),
        sa.Column("canonical_name", sa.String(length=255), nullable=True),
        sa.Column("normalized_name", sa.String(length=255), nullable=True),
        sa.Column("lifecycle_status", sa.String(length=32), nullable=False, server_default="active"),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_entity_normalized_name", "entity", ["normalized_name"], unique=False)
    op.create_table(
        "entity_identifier",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("entity_id", sa.Uuid(), nullable=False),
        sa.Column("scheme_code", sa.String(length=64), nullable=False),
        sa.Column("raw_value", sa.String(length=255), nullable=False),
        sa.Column("normalized_value", sa.String(length=255), nullable=False),
        sa.Column("country_code", sa.String(length=8), nullable=True),
        sa.Column("source_system", sa.String(length=64), nullable=True),
        sa.Column("confidence_score", sa.Float(), nullable=True),
        sa.Column("is_primary", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("review_status", sa.String(length=32), nullable=False, server_default="confirmed"),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["entity_id"], ["entity.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["scheme_code"], ["identifier_scheme_catalog.code"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("entity_id", "scheme_code", "normalized_value", name="uq_entity_identifier_entity_scheme_value"),
    )
    op.create_index("ix_entity_identifier_entity_active", "entity_identifier", ["entity_id", "is_active"], unique=False)
    op.create_index(
        "ix_entity_identifier_scheme_normalized",
        "entity_identifier",
        ["scheme_code", "normalized_value"],
        unique=False,
    )
    op.create_index("ix_entity_identifier_entity_id", "entity_identifier", ["entity_id"], unique=False)
    op.create_table(
        "entity_identifier_conflict",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("scheme_code", sa.String(length=64), nullable=False),
        sa.Column("normalized_value", sa.String(length=255), nullable=False),
        sa.Column("left_entity_id", sa.Uuid(), nullable=True),
        sa.Column("right_entity_id", sa.Uuid(), nullable=True),
        sa.Column("conflict_type", sa.String(length=32), nullable=False, server_default="duplicate_identifier"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="open"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["left_entity_id"], ["entity.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["right_entity_id"], ["entity.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["scheme_code"], ["identifier_scheme_catalog.code"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_entity_identifier_conflict_scheme_normalized",
        "entity_identifier_conflict",
        ["scheme_code", "normalized_value"],
        unique=False,
    )
    op.create_index(
        "ix_entity_identifier_conflict_left_entity_id",
        "entity_identifier_conflict",
        ["left_entity_id"],
        unique=False,
    )
    op.create_index(
        "ix_entity_identifier_conflict_right_entity_id",
        "entity_identifier_conflict",
        ["right_entity_id"],
        unique=False,
    )
    op.create_table(
        "entity_match_review",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("review_key", sa.String(length=255), nullable=False),
        sa.Column("scheme_code", sa.String(length=64), nullable=True),
        sa.Column("normalized_value", sa.String(length=255), nullable=True),
        sa.Column("candidate_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="open"),
        sa.Column("decision", sa.String(length=64), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["scheme_code"], ["identifier_scheme_catalog.code"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_entity_match_review_review_key", "entity_match_review", ["review_key"], unique=True)
    op.create_index(
        "ix_entity_match_review_scheme_normalized",
        "entity_match_review",
        ["scheme_code", "normalized_value"],
        unique=False,
    )
    op.create_table(
        "supplier_view",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("entity_id", sa.Uuid(), nullable=False),
        sa.Column("supplier_id", sa.Uuid(), nullable=True),
        sa.Column("supplier_tax_id", sa.String(length=32), nullable=True),
        sa.Column("canonical_name", sa.String(length=255), nullable=True),
        sa.Column("normalized_name", sa.String(length=255), nullable=True),
        sa.Column("rupe_status", sa.String(length=64), nullable=True),
        sa.Column("dgi_cert_status", sa.String(length=64), nullable=True),
        sa.Column("coverage_status", sa.String(length=32), nullable=False, server_default="partial"),
        sa.Column("last_activity_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["entity_id"], ["entity.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["supplier_id"], ["suppliers.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("entity_id"),
        sa.UniqueConstraint("supplier_id"),
    )
    op.create_index("ix_supplier_view_entity_id", "supplier_view", ["entity_id"], unique=True)
    op.create_index("ix_supplier_view_supplier_id", "supplier_view", ["supplier_id"], unique=True)
    op.create_index("ix_supplier_view_supplier_tax_id", "supplier_view", ["supplier_tax_id"], unique=False)
    op.create_index("ix_supplier_view_normalized_name", "supplier_view", ["normalized_name"], unique=False)

    scheme_table = sa.table(
        "identifier_scheme_catalog",
        sa.column("code", sa.String),
        sa.column("label", sa.String),
        sa.column("country_code", sa.String),
        sa.column("normalizer_key", sa.String),
        sa.column("description", sa.Text),
        sa.column("is_active", sa.Boolean),
        sa.column("metadata_json", sa.JSON),
    )
    op.bulk_insert(scheme_table, SCHEME_SEED_ROWS)


def downgrade() -> None:
    op.drop_index("ix_supplier_view_normalized_name", table_name="supplier_view")
    op.drop_index("ix_supplier_view_supplier_tax_id", table_name="supplier_view")
    op.drop_index("ix_supplier_view_supplier_id", table_name="supplier_view")
    op.drop_index("ix_supplier_view_entity_id", table_name="supplier_view")
    op.drop_table("supplier_view")

    op.drop_index("ix_entity_match_review_scheme_normalized", table_name="entity_match_review")
    op.drop_index("ix_entity_match_review_review_key", table_name="entity_match_review")
    op.drop_table("entity_match_review")

    op.drop_index("ix_entity_identifier_conflict_right_entity_id", table_name="entity_identifier_conflict")
    op.drop_index("ix_entity_identifier_conflict_left_entity_id", table_name="entity_identifier_conflict")
    op.drop_index("ix_entity_identifier_conflict_scheme_normalized", table_name="entity_identifier_conflict")
    op.drop_table("entity_identifier_conflict")

    op.drop_index("ix_entity_identifier_entity_id", table_name="entity_identifier")
    op.drop_index("ix_entity_identifier_scheme_normalized", table_name="entity_identifier")
    op.drop_index("ix_entity_identifier_entity_active", table_name="entity_identifier")
    op.drop_table("entity_identifier")

    op.drop_index("ix_entity_normalized_name", table_name="entity")
    op.drop_table("entity")

    op.drop_table("identifier_scheme_catalog")
