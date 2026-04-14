from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory


def test_latest_migration_registers_document_segments_revision_and_tables() -> None:
    config = Config(str(Path("alembic.ini").resolve()))
    script = ScriptDirectory.from_config(config)
    migration_path = Path("alembic/versions/20260414_0018_document_segments.py")
    migration_text = migration_path.read_text(encoding="utf-8")

    assert script.get_current_head() == "20260414_0018"
    assert "op.create_table(" in migration_text
    assert '"document_segments"' in migration_text
    assert '"segment_type"' in migration_text
    assert '"section_label"' in migration_text
