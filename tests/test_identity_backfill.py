from __future__ import annotations

import uuid
from contextlib import contextmanager
from datetime import UTC, datetime

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.services.identity_backfill import BACKFILL_SOURCE, IdentityBackfillService
from procurement_db.base import Base
from procurement_db.models import Entity, EntityIdentifier, EntityIdentifierConflict, EntityMatchReview, IdentifierSchemeCatalog, Supplier, SupplierView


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
    rupe_status: str | None = None,
    dgi_cert_status: str | None = None,
) -> None:
    with session_manager.session() as session:
        session.add(
            Supplier(
                id=supplier_id,
                tax_id=tax_id,
                name=name,
                normalized_name=normalized_name,
                rupe_status=rupe_status,
                dgi_cert_status=dgi_cert_status,
                last_activity_at=datetime(2026, 4, 17, 12, 0, tzinfo=UTC),
            )
        )
        session.commit()


def test_backfill_creates_entity_identifier_and_supplier_view() -> None:
    session_manager = build_session_manager()
    seed_scheme(session_manager)
    supplier_id = uuid.uuid4()
    add_supplier(
        session_manager,
        supplier_id=supplier_id,
        tax_id="21.668.499/0015",
        name="ACME SA",
        normalized_name="ACME SA",
        rupe_status="ACTIVO",
        dgi_cert_status="valid",
    )

    result = IdentityBackfillService(session_manager).backfill_from_suppliers()

    assert result.suppliers_seen == 1
    assert result.entities_created == 1
    assert result.entities_existing == 0
    assert result.identifiers_created == 1
    assert result.identifiers_existing == 0
    assert result.ambiguous_identifiers_skipped == 0
    assert result.supplier_views_created == 1
    assert result.supplier_views_existing == 0
    assert result.conflicts_created == 0
    assert result.conflicts_existing == 0
    assert result.applied is True
    with session_manager.session() as session:
        entity = session.get(Entity, supplier_id)
        assert entity is not None
        assert entity.canonical_name == "ACME SA"
        assert entity.metadata_json["backfill_source"] == BACKFILL_SOURCE
        identifier = session.scalar(
            select(EntityIdentifier).where(
                EntityIdentifier.entity_id == supplier_id,
                EntityIdentifier.scheme_code == "rut_uy",
            )
        )
        assert identifier is not None
        assert identifier.normalized_value == "216684990015"
        supplier_view = session.scalar(select(SupplierView).where(SupplierView.supplier_id == supplier_id))
        assert supplier_view is not None
        assert supplier_view.entity_id == supplier_id
        assert supplier_view.coverage_status == "strong"


def test_backfill_is_idempotent() -> None:
    session_manager = build_session_manager()
    seed_scheme(session_manager)
    supplier_id = uuid.uuid4()
    add_supplier(
        session_manager,
        supplier_id=supplier_id,
        tax_id="216684990015",
        name="ACME SA",
        normalized_name="ACME SA",
    )
    service = IdentityBackfillService(session_manager)

    first = service.backfill_from_suppliers()
    second = service.backfill_from_suppliers()

    assert first.entities_created == 1
    assert second.entities_created == 0
    assert second.entities_existing == 1
    assert second.identifiers_created == 0
    assert second.identifiers_existing == 1
    assert second.ambiguous_identifiers_skipped == 0
    assert second.supplier_views_created == 0
    assert second.supplier_views_existing == 1
    with session_manager.session() as session:
        assert session.scalar(select(func.count()).select_from(Entity)) == 1
        assert session.scalar(select(func.count()).select_from(EntityIdentifier)) == 1
        assert session.scalar(select(func.count()).select_from(SupplierView)) == 1


def test_backfill_skips_ambiguous_normalized_identifier_and_creates_match_review() -> None:
    session_manager = build_session_manager()
    seed_scheme(session_manager)
    first_supplier_id = uuid.uuid4()
    second_supplier_id = uuid.uuid4()
    add_supplier(
        session_manager,
        supplier_id=first_supplier_id,
        tax_id="219999990019",
        name="Proveedor Uno",
        normalized_name="PROVEEDOR UNO",
    )
    add_supplier(
        session_manager,
        supplier_id=second_supplier_id,
        tax_id="21.999.999/0019",
        name="Proveedor Dos",
        normalized_name="PROVEEDOR DOS",
    )

    result = IdentityBackfillService(session_manager).backfill_from_suppliers()

    assert result.suppliers_seen == 2
    assert result.entities_created == 2
    assert result.identifiers_created == 0
    assert result.ambiguous_identifiers_skipped == 2
    assert result.conflicts_created == 0
    assert result.conflicts_existing == 0
    with session_manager.session() as session:
        identifiers = session.scalars(
            select(EntityIdentifier).where(
                EntityIdentifier.scheme_code == "rut_uy",
                EntityIdentifier.normalized_value == "219999990019",
                EntityIdentifier.is_active.is_(True),
            )
        ).all()
        assert len(identifiers) == 0
        reviews = session.scalars(select(EntityMatchReview)).all()
        assert len(reviews) == 1
        assert reviews[0].normalized_value == "219999990019"
        assert reviews[0].candidate_count == 2


def test_backfill_skips_invalid_rut_without_blocking_entity_and_supplier_view() -> None:
    session_manager = build_session_manager()
    seed_scheme(session_manager)
    supplier_id = uuid.uuid4()
    add_supplier(
        session_manager,
        supplier_id=supplier_id,
        tax_id="ABC",
        name="Sin RUT Valido",
        normalized_name="SIN RUT VALIDO",
    )

    result = IdentityBackfillService(session_manager).backfill_from_suppliers()

    assert result.entities_created == 1
    assert result.supplier_views_created == 1
    assert result.identifiers_created == 0
    assert result.invalid_identifiers_skipped == 1
    assert result.ambiguous_identifiers_skipped == 0
    with session_manager.session() as session:
        assert session.get(Entity, supplier_id) is not None
        assert session.scalar(select(EntityIdentifier).where(EntityIdentifier.entity_id == supplier_id)) is None
        assert session.scalar(select(SupplierView).where(SupplierView.supplier_id == supplier_id)) is not None


def test_backfill_dry_run_rolls_back_changes() -> None:
    session_manager = build_session_manager()
    seed_scheme(session_manager)
    supplier_id = uuid.uuid4()
    add_supplier(
        session_manager,
        supplier_id=supplier_id,
        tax_id="216684990015",
        name="ACME SA",
        normalized_name="ACME SA",
    )

    result = IdentityBackfillService(session_manager).backfill_from_suppliers(apply=False)

    assert result.applied is False
    assert result.entities_created == 1
    assert result.identifiers_created == 1
    assert result.supplier_views_created == 1
    assert result.ambiguous_identifiers_skipped == 0
    with session_manager.session() as session:
        assert session.scalar(select(func.count()).select_from(Entity)) == 0
        assert session.scalar(select(func.count()).select_from(EntityIdentifier)) == 0
        assert session.scalar(select(func.count()).select_from(SupplierView)) == 0


def test_backfill_limit_scopes_processed_suppliers() -> None:
    session_manager = build_session_manager()
    seed_scheme(session_manager)
    add_supplier(
        session_manager,
        supplier_id=uuid.uuid4(),
        tax_id="216684990015",
        name="Proveedor Uno",
        normalized_name="PROVEEDOR UNO",
    )
    add_supplier(
        session_manager,
        supplier_id=uuid.uuid4(),
        tax_id="219999990019",
        name="Proveedor Dos",
        normalized_name="PROVEEDOR DOS",
    )

    result = IdentityBackfillService(session_manager).backfill_from_suppliers(limit=1)

    assert result.suppliers_seen == 1
    with session_manager.session() as session:
        assert session.scalar(select(func.count()).select_from(Entity)) == 1


def test_backfill_does_not_bind_single_supplier_when_duplicate_exists_outside_limit() -> None:
    session_manager = build_session_manager()
    seed_scheme(session_manager)
    first_supplier_id = uuid.uuid4()
    second_supplier_id = uuid.uuid4()
    add_supplier(
        session_manager,
        supplier_id=first_supplier_id,
        tax_id="020072320014",
        name="Proveedor Uno",
        normalized_name="PROVEEDOR UNO",
    )
    add_supplier(
        session_manager,
        supplier_id=second_supplier_id,
        tax_id="20072320014",
        name="Proveedor Dos",
        normalized_name="PROVEEDOR DOS",
    )

    result = IdentityBackfillService(session_manager).backfill_from_suppliers(limit=1)

    assert result.suppliers_seen == 1
    assert result.identifiers_created == 0
    assert result.ambiguous_identifiers_skipped == 1
    with session_manager.session() as session:
        assert session.scalar(select(func.count()).select_from(EntityIdentifier)) == 0
        review = session.scalar(select(EntityMatchReview).where(EntityMatchReview.normalized_value == "020072320014"))
        assert review is not None
        assert review.candidate_count == 2
