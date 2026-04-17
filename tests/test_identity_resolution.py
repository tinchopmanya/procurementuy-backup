from __future__ import annotations

from contextlib import contextmanager

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.services.identity import EntityResolutionService, IdentifierNormalizationError, normalize_rut_uy
from procurement_db.base import Base
from procurement_db.models import Entity, EntityIdentifier, IdentifierSchemeCatalog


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


def seed_identity_fixture(session_manager: StubSessionManager) -> None:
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
        entity_exact = Entity(canonical_name="ACME SA", normalized_name="ACME SA", metadata_json={})
        entity_amb_a = Entity(canonical_name="Biomedica A", normalized_name="BIOMEDICA A", metadata_json={})
        entity_amb_b = Entity(canonical_name="Biomedica B", normalized_name="BIOMEDICA B", metadata_json={})
        session.add_all([entity_exact, entity_amb_a, entity_amb_b])
        session.flush()
        session.add_all(
            [
                EntityIdentifier(
                    entity_id=entity_exact.id,
                    scheme_code="rut_uy",
                    raw_value="216684990015",
                    normalized_value="216684990015",
                    is_primary=True,
                    is_active=True,
                    review_status="confirmed",
                    metadata_json={},
                ),
                EntityIdentifier(
                    entity_id=entity_amb_a.id,
                    scheme_code="rut_uy",
                    raw_value="219999990019",
                    normalized_value="219999990019",
                    is_primary=True,
                    is_active=True,
                    review_status="confirmed",
                    metadata_json={},
                ),
                EntityIdentifier(
                    entity_id=entity_amb_b.id,
                    scheme_code="rut_uy",
                    raw_value="21.999.999/0019",
                    normalized_value="219999990019",
                    is_primary=True,
                    is_active=True,
                    review_status="candidate",
                    metadata_json={},
                ),
            ]
        )
        session.commit()


def test_normalize_rut_uy_strips_non_digits_and_pads() -> None:
    assert normalize_rut_uy("21.668.499/0015") == "216684990015"
    assert normalize_rut_uy("21668499015") == "021668499015"


@pytest.mark.parametrize("raw_value", ["", "abc", "1234567", "0", "000000000000", "1234567890123"])
def test_normalize_rut_uy_rejects_invalid_values(raw_value: str) -> None:
    with pytest.raises(IdentifierNormalizationError):
        normalize_rut_uy(raw_value)


def test_resolve_exact_returns_exact_match() -> None:
    session_manager = build_session_manager()
    seed_identity_fixture(session_manager)
    service = EntityResolutionService(session_manager)

    result = service.resolve_exact("rut_uy", "21.668.499/0015")

    assert result.status == "exact"
    assert result.normalized_value == "216684990015"
    assert result.candidate_count == 1
    assert result.entity_id is not None
    assert result.candidates[0].canonical_name == "ACME SA"


def test_resolve_exact_returns_needs_review_when_multiple_active_matches_exist() -> None:
    session_manager = build_session_manager()
    seed_identity_fixture(session_manager)
    service = EntityResolutionService(session_manager)

    result = service.resolve_exact("rut_uy", "219999990019")

    assert result.status == "needs_review"
    assert result.normalized_value == "219999990019"
    assert result.entity_id is None
    assert result.candidate_count == 2
    assert {candidate.canonical_name for candidate in result.candidates} == {"Biomedica A", "Biomedica B"}


def test_resolve_exact_returns_not_found_when_no_active_match_exists() -> None:
    session_manager = build_session_manager()
    seed_identity_fixture(session_manager)
    service = EntityResolutionService(session_manager)

    result = service.resolve_exact("rut_uy", "210231300018")

    assert result.status == "not_found"
    assert result.normalized_value == "210231300018"
    assert result.entity_id is None
    assert result.candidate_count == 0
    assert result.candidates == []


def test_entity_identifier_unique_constraint_applies_within_same_entity() -> None:
    session_manager = build_session_manager()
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
        entity = Entity(canonical_name="ACME SA", normalized_name="ACME SA", metadata_json={})
        session.add(entity)
        session.flush()
        session.add(
            EntityIdentifier(
                entity_id=entity.id,
                scheme_code="rut_uy",
                raw_value="216684990015",
                normalized_value="216684990015",
                is_primary=True,
                is_active=True,
                review_status="confirmed",
                metadata_json={},
            )
        )
        session.flush()
        session.add(
            EntityIdentifier(
                entity_id=entity.id,
                scheme_code="rut_uy",
                raw_value="21.668.499/0015",
                normalized_value="216684990015",
                is_primary=False,
                is_active=True,
                review_status="confirmed",
                metadata_json={},
            )
        )
        with pytest.raises(IntegrityError):
            session.flush()
