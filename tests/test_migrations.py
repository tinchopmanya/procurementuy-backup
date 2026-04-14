from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory


def test_latest_migration_registers_product_alerts_revision_and_tables() -> None:
    config = Config(str(Path("alembic.ini").resolve()))
    script = ScriptDirectory.from_config(config)
    migration_path = Path("alembic/versions/20260414_0017_product_alerts_and_watches.py")
    migration_text = migration_path.read_text(encoding="utf-8")

    assert script.get_current_head() == "20260414_0017"
    assert "op.create_table(" in migration_text
    assert '"saved_searches"' in migration_text
    assert '"alert_profiles"' in migration_text
    assert '"tender_watches"' in migration_text
