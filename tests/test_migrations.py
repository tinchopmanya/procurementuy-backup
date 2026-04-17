from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory


def test_latest_migration_registers_identity_block1_revision_and_tables() -> None:
    config = Config(str(Path("alembic.ini").resolve()))
    script = ScriptDirectory.from_config(config)
    migration_path = Path("alembic/versions/20260417_0019_identity_v31_block1.py")
    migration_text = migration_path.read_text(encoding="utf-8")

    assert script.get_current_head() == "20260417_0019"
    assert "op.create_table(" in migration_text
    assert '"identifier_scheme_catalog"' in migration_text
    assert '"entity"' in migration_text
    assert '"entity_identifier"' in migration_text
    assert '"entity_identifier_conflict"' in migration_text
    assert '"entity_match_review"' in migration_text
    assert '"supplier_view"' in migration_text
    assert '"rut_uy"' in migration_text
    assert '"rupe_uy"' in migration_text
