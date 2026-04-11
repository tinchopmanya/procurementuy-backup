"""tender documents base

Revision ID: 20260407_0003
Revises: 20260407_0002
Create Date: 2026-04-07 23:20:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20260407_0003"
down_revision = "20260407_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("documents", sa.Column("document_type", sa.String(length=64), nullable=True))
    op.add_column("documents", sa.Column("file_name", sa.String(length=255), nullable=True))
    op.add_column("documents", sa.Column("title", sa.Text(), nullable=True))
    op.add_column("documents", sa.Column("storage_path", sa.String(length=500), nullable=True))
    op.add_column("documents", sa.Column("sha256", sa.String(length=64), nullable=True))
    op.add_column("documents", sa.Column("mime_type", sa.String(length=100), nullable=True))
    op.add_column("documents", sa.Column("downloaded_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("documents", sa.Column("content_bytes", sa.LargeBinary(), nullable=True))

    op.execute("UPDATE documents SET document_type = 'attachment' WHERE document_type IS NULL")
    op.execute("UPDATE documents SET file_name = split_part(storage_key, '/', array_length(string_to_array(storage_key, '/'), 1)) WHERE file_name IS NULL")
    op.execute("UPDATE documents SET storage_path = storage_key WHERE storage_path IS NULL")
    op.execute("UPDATE documents SET sha256 = checksum_sha256 WHERE sha256 IS NULL")
    op.execute("UPDATE documents SET mime_type = media_type WHERE mime_type IS NULL")
    op.execute("UPDATE documents SET downloaded_at = created_at WHERE downloaded_at IS NULL")
    op.execute("UPDATE documents SET source_url = COALESCE(source_url, '')")

    op.alter_column("documents", "document_type", nullable=False)
    op.alter_column("documents", "file_name", nullable=False)
    op.alter_column("documents", "source_url", existing_type=sa.String(length=1000), nullable=False)
    op.alter_column("documents", "storage_path", nullable=False)
    op.alter_column("documents", "sha256", nullable=False)

    op.create_index("ix_documents_source_url", "documents", ["source_url"], unique=False)
    op.create_index("ix_documents_storage_path", "documents", ["storage_path"], unique=False)

    op.drop_column("documents", "storage_key")
    op.drop_column("documents", "media_type")
    op.drop_column("documents", "checksum_sha256")


def downgrade() -> None:
    op.add_column("documents", sa.Column("checksum_sha256", sa.String(length=64), nullable=True))
    op.add_column("documents", sa.Column("media_type", sa.String(length=100), nullable=True))
    op.add_column("documents", sa.Column("storage_key", sa.String(length=500), nullable=True))

    op.execute("UPDATE documents SET storage_key = storage_path WHERE storage_key IS NULL")
    op.execute("UPDATE documents SET media_type = mime_type WHERE media_type IS NULL")
    op.execute("UPDATE documents SET checksum_sha256 = sha256 WHERE checksum_sha256 IS NULL")

    op.alter_column("documents", "storage_key", nullable=False)

    op.drop_index("ix_documents_storage_path", table_name="documents")
    op.drop_index("ix_documents_source_url", table_name="documents")
    op.drop_column("documents", "content_bytes")
    op.drop_column("documents", "downloaded_at")
    op.drop_column("documents", "mime_type")
    op.drop_column("documents", "sha256")
    op.drop_column("documents", "storage_path")
    op.drop_column("documents", "title")
    op.drop_column("documents", "file_name")
    op.drop_column("documents", "document_type")
