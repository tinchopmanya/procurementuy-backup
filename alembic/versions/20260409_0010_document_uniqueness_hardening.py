"""document uniqueness hardening

Revision ID: 20260409_0010
Revises: 20260408_0009
Create Date: 2026-04-09 10:10:00
"""

from alembic import op


revision = "20260409_0010"
down_revision = "20260408_0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        WITH ranked_documents AS (
            SELECT
                d.id,
                ROW_NUMBER() OVER (
                    PARTITION BY d.tender_id, d.source_url
                    ORDER BY
                        COALESCE(f.fact_count, 0) DESC,
                        COALESCE(p.page_count, 0) DESC,
                        CASE WHEN d.text_extraction_status = 'completed' THEN 1 ELSE 0 END DESC,
                        CASE WHEN d.content_bytes IS NOT NULL THEN 1 ELSE 0 END DESC,
                        d.downloaded_at DESC NULLS LAST,
                        d.created_at DESC,
                        d.id DESC
                ) AS row_rank
            FROM documents d
            LEFT JOIN (
                SELECT document_id, COUNT(*) AS page_count
                FROM document_page_text
                GROUP BY document_id
            ) p ON p.document_id = d.id
            LEFT JOIN (
                SELECT document_id, COUNT(*) AS fact_count
                FROM extracted_facts
                GROUP BY document_id
            ) f ON f.document_id = d.id
        )
        DELETE FROM documents d
        USING ranked_documents ranked
        WHERE d.id = ranked.id
          AND ranked.row_rank > 1
        """
    )

    op.create_unique_constraint(
        "uq_documents_tender_source_url",
        "documents",
        ["tender_id", "source_url"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_documents_tender_source_url", "documents", type_="unique")
