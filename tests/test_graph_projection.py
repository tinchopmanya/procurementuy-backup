from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.services.graph_projection import GraphProjectionService
from app.services.identity_backfill import IdentityBackfillService
from procurement_db.base import Base
from procurement_db.models import (
    Document,
    ExtractedFact,
    ExtractionRun,
    IdentifierSchemeCatalog,
    Organization,
    Supplier,
    SupplierAwardHistory,
    Tender,
)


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


def seed_graph_projection_fixture(session_manager: StubSessionManager) -> None:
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
        org = Organization(name="ASSE", country_code="UY")
        session.add(org)
        session.flush()
        tender = Tender(
            external_id="ocds-uy-graph-1",
            title="Licitacion de insumos",
            summary="Graph projection fixture",
            status="active",
            procurement_method="LP",
            source_record_id="graph-proj-1",
            buyer_id=org.id,
            published_at=datetime(2026, 4, 1, 9, 0, tzinfo=timezone.utc),
            closing_at=datetime(2026, 4, 20, 12, 0, tzinfo=timezone.utc),
        )
        session.add(tender)
        session.flush()
        supplier = Supplier(
            tax_id="216684990015",
            name="ACME Salud SA",
            normalized_name="ACME SALUD SA",
            identity_source="rupe",
            rupe_status="active",
        )
        session.add(supplier)
        session.flush()
        extraction_run = ExtractionRun(
            extractor_name="deterministic_rules_v1",
            status="completed",
            started_at=datetime(2026, 4, 2, 10, 0, tzinfo=timezone.utc),
            finished_at=datetime(2026, 4, 2, 10, 1, tzinfo=timezone.utc),
            documents_seen=1,
            facts_written=2,
        )
        session.add(extraction_run)
        session.flush()
        document = Document(
            tender_id=tender.id,
            document_type="pliego",
            file_name="pliego_1.pdf",
            title="Pliego",
            source_url="https://example.test/pliego_1.pdf",
            storage_path="docs/pliego_1.pdf",
            sha256="1" * 64,
            text_extraction_status="completed",
        )
        session.add(document)
        session.flush()
        session.add_all(
            [
                ExtractedFact(
                    extraction_run_id=extraction_run.id,
                    document_id=document.id,
                    fact_name="item",
                    fact_value="Jeringas",
                    fact_value_text="Jeringas",
                    source_snippet="Item jeringas",
                    page_from=1,
                    page_to=1,
                    confidence=0.9,
                    extractor_name="deterministic_rules_v1",
                ),
                ExtractedFact(
                    extraction_run_id=extraction_run.id,
                    document_id=document.id,
                    fact_name="rule_guarantee",
                    fact_value="Garantia 2%",
                    fact_value_text="Garantia 2%",
                    source_snippet="Garantia de mantenimiento 2%",
                    page_from=1,
                    page_to=1,
                    confidence=0.93,
                    extractor_name="deterministic_rules_v1",
                ),
                SupplierAwardHistory(
                    supplier_id=supplier.id,
                    supplier_tax_id=supplier.tax_id,
                    supplier_name=supplier.name,
                    supplier_normalized_name=supplier.normalized_name,
                    buyer_name="ASSE",
                    buyer_normalized_name="ASSE",
                    ocid=tender.external_id,
                    award_id="award-graph-1",
                    award_title="Adjudicacion parcial",
                    award_status="active",
                    award_date=datetime(2026, 4, 5, 10, 0, tzinfo=timezone.utc),
                    award_document_url="https://example.test/award1.pdf",
                ),
            ]
        )
        session.commit()
    IdentityBackfillService(session_manager).backfill_from_suppliers(apply=True)


class StubNeo4jClient:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []

    def run_query(self, query: str, parameters: dict | None = None) -> list[dict]:
        self.calls.append((query.strip(), parameters or {}))
        return []


def test_graph_projection_uses_entity_and_supplier_view_model() -> None:
    session_manager = build_session_manager()
    seed_graph_projection_fixture(session_manager)
    client = StubNeo4jClient()

    result = GraphProjectionService(session_manager, client).reload_projection(reset=True)

    assert result.entity_nodes >= 1
    assert result.supplier_view_nodes >= 1
    assert result.awarded_edges >= 1
    assert result.has_procurement_view_edges >= 1

    joined_queries = "\n".join(query for query, _ in client.calls)
    assert "MERGE (e:Entity" in joined_queries
    assert "MERGE (sv:SupplierView" in joined_queries
    assert "MERGE (e)-[:HAS_PROCUREMENT_VIEW]->(sv)" in joined_queries
    assert "MERGE (sv)-[:AWARDED]->(t)" in joined_queries
    assert ":Supplier {" not in joined_queries


def test_graph_projection_can_reset_managed_labels() -> None:
    session_manager = build_session_manager()
    seed_graph_projection_fixture(session_manager)
    client = StubNeo4jClient()

    GraphProjectionService(session_manager, client).reload_projection(reset=True, limit_tenders=1)

    assert any("DETACH DELETE n" in query for query, _ in client.calls)
