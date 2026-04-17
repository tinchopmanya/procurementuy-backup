from __future__ import annotations

import io
import json
import uuid
from contextlib import redirect_stdout
from contextlib import contextmanager
from datetime import UTC, datetime

from sqlalchemy import create_engine
from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.cli import identity_backfill as cli_backfill
from procurement_db.base import Base
from procurement_db.models import Entity, EntityIdentifier, EntityIdentifierConflict, IdentifierSchemeCatalog, Supplier, SupplierView


class StubSessionManager:
    def __init__(self, session_factory) -> None:
        self._session_factory = session_factory

    @contextmanager
    def session(self):
        session = self._session_factory()
        try:
            yield session
        finally:
            session.close()


def build_session_manager() -> StubSessionManager:
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    return StubSessionManager(session_factory)


def seed_scheme(session_manager: StubSessionManager) -> None:
    with session_manager.session() as session:
        session.add(
            IdentifierSchemeCatalog(
                code="rut_uy",
                label="RUT Uruguay",
                country_code="UY",
                normalizer_key="rut_uy",
                metadata_json={},
            )
        )
        session.commit()


def add_supplier(
    session_manager: StubSessionManager,
    *,
    supplier_id: uuid.UUID,
    tax_id: str,
    name: str,
    normalized_name: str,
) -> None:
    with session_manager.session() as session:
        session.add(
            Supplier(
                id=supplier_id,
                tax_id=tax_id,
                name=name,
                normalized_name=normalized_name,
                last_activity_at=datetime(2026, 4, 17, 12, 0, tzinfo=UTC),
            )
        )
        session.commit()


def test_run_identity_backfill_dry_run_prints_metrics_without_writes() -> None:
    session_manager = build_session_manager()
    seed_scheme(session_manager)
    add_supplier(
        session_manager,
        supplier_id=uuid.uuid4(),
        tax_id="216684990015",
        name="ACME SA",
        normalized_name="ACME SA",
    )
    buffer = io.StringIO()

    with redirect_stdout(buffer):
        result = cli_backfill.run_identity_backfill(apply=False, session_manager=session_manager)

    output = buffer.getvalue()
    assert result.applied is False
    assert "identity_backfill_summary=" in output
    summary = json.loads(output.split("identity_backfill_summary=", 1)[1].strip())
    assert summary["entities_created"] == 1
    assert summary["applied"] is False
    with session_manager.session() as session:
        assert session.scalar(select(func.count()).select_from(Entity)) == 0


def test_run_identity_backfill_apply_writes_and_reports_conflicts() -> None:
    session_manager = build_session_manager()
    seed_scheme(session_manager)
    add_supplier(
        session_manager,
        supplier_id=uuid.uuid4(),
        tax_id="219999990019",
        name="Proveedor Uno",
        normalized_name="PROVEEDOR UNO",
    )
    add_supplier(
        session_manager,
        supplier_id=uuid.uuid4(),
        tax_id="21.999.999/0019",
        name="Proveedor Dos",
        normalized_name="PROVEEDOR DOS",
    )
    buffer = io.StringIO()

    with redirect_stdout(buffer):
        result = cli_backfill.run_identity_backfill(apply=True, session_manager=session_manager, verbose=True)

    output = buffer.getvalue()
    assert result.applied is True
    assert "identity_backfill_plan=" in output
    assert "identity_backfill_summary=" in output
    with session_manager.session() as session:
        assert session.scalar(select(func.count()).select_from(Entity)) == 2
        assert session.scalar(select(func.count()).select_from(EntityIdentifier)) == 1
        assert session.scalar(select(func.count()).select_from(SupplierView)) == 2
        assert session.scalar(select(func.count()).select_from(EntityIdentifierConflict)) == 1


def test_main_defaults_to_dry_run_and_limit_is_honored() -> None:
    session_manager = build_session_manager()
    seed_scheme(session_manager)
    first_id = uuid.uuid4()
    second_id = uuid.uuid4()
    add_supplier(
        session_manager,
        supplier_id=first_id,
        tax_id="216684990015",
        name="Proveedor Uno",
        normalized_name="PROVEEDOR UNO",
    )
    add_supplier(
        session_manager,
        supplier_id=second_id,
        tax_id="219999990019",
        name="Proveedor Dos",
        normalized_name="PROVEEDOR DOS",
    )
    cli_backfill.db_session_manager = session_manager
    buffer = io.StringIO()

    with redirect_stdout(buffer):
        exit_code = cli_backfill.main(["--limit", "1"])

    output = buffer.getvalue()
    assert exit_code == 0
    assert "identity_backfill_notice=dry-run completed without database writes" in output
    summary = json.loads(output.split("identity_backfill_summary=", 1)[1].splitlines()[0].strip())
    assert summary["suppliers_seen"] == 1
    with session_manager.session() as session:
        assert session.scalar(select(func.count()).select_from(Entity)) == 0
