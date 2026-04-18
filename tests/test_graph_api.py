from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.services.graph import GraphQueryService
from app.services.identity_backfill import IdentityBackfillService
from procurement_db.base import Base
from procurement_db.models import (
    Document,
    DocumentSegment,
    IdentifierSchemeCatalog,
    ExtractedFact,
    ExtractionRun,
    Organization,
    Supplier,
    SupplierAwardHistory,
    Tender,
    TenderScore,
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


def seed_graph_fixture(session_manager: StubSessionManager) -> None:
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
        org_1 = Organization(name="ASSE", country_code="UY")
        org_2 = Organization(name="Intendencia Canelones", country_code="UY")
        session.add_all([org_1, org_2])
        session.flush()

        tender_1 = Tender(
            external_id="ocds-uy-graph-1",
            title="Licitación de insumos",
            summary="Graph fixture",
            status="active",
            procurement_method="LP",
            source_record_id="graph-1",
            buyer_id=org_1.id,
            published_at=datetime(2026, 4, 1, 9, 0, tzinfo=timezone.utc),
            closing_at=datetime(2026, 4, 20, 12, 0, tzinfo=timezone.utc),
        )
        tender_2 = Tender(
            external_id="ocds-uy-graph-2",
            title="Licitación de mantenimiento",
            summary="Graph fixture 2",
            status="planning",
            procurement_method="CD",
            source_record_id="graph-2",
            buyer_id=org_2.id,
            published_at=datetime(2026, 4, 3, 9, 0, tzinfo=timezone.utc),
            closing_at=datetime(2026, 4, 24, 12, 0, tzinfo=timezone.utc),
        )
        session.add_all([tender_1, tender_2])
        session.flush()

        extraction_run = ExtractionRun(
            extractor_name="deterministic_rules_v1",
            status="completed",
            started_at=datetime(2026, 4, 2, 10, 0, tzinfo=timezone.utc),
            finished_at=datetime(2026, 4, 2, 10, 1, tzinfo=timezone.utc),
            documents_seen=2,
            facts_written=3,
        )
        session.add(extraction_run)
        session.flush()

        doc_1 = Document(
            tender_id=tender_1.id,
            document_type="pliego",
            file_name="pliego_1.pdf",
            title=None,
            source_url="https://example.test/pliego_1.pdf",
            storage_path="docs/pliego_1.pdf",
            sha256="1" * 64,
            text_extraction_status="completed",
        )
        doc_2 = Document(
            tender_id=tender_2.id,
            document_type="anexo",
            file_name="anexo_2.pdf",
            title="Anexo técnico",
            source_url="https://example.test/anexo_2.pdf",
            storage_path="docs/anexo_2.pdf",
            sha256="2" * 64,
            text_extraction_status="pending",
        )
        session.add_all([doc_1, doc_2])
        session.flush()

        session.add(
            DocumentSegment(
                document_id=doc_1.id,
                page_from=2,
                page_to=2,
                segment_order=1,
                segment_type="section",
                section_label="Garantias",
                text_content="Garantia de mantenimiento 2% para la oferta presentada.",
                metadata_json={"implemented": True},
            )
        )

        session.add_all(
            [
                Supplier(
                    tax_id="216684990015",
                    name="ACME Salud SA",
                    normalized_name="ACME SALUD SA",
                    identity_source="rupe",
                    rupe_status="active",
                ),
                TenderScore(
                    tender_id=tender_1.id,
                    scorer_name="deterministic_v1",
                    opportunity_score=82.0,
                    opportunity_bucket="follow",
                    risk_score=23.0,
                    risk_bucket="low",
                    reasons_json=[],
                    scored_at=datetime(2026, 4, 2, 10, 30, tzinfo=timezone.utc),
                ),
                ExtractedFact(
                    extraction_run_id=extraction_run.id,
                    document_id=doc_1.id,
                    fact_name="rule_guarantee",
                    fact_value="Garantía 2%",
                    fact_value_text="Garantía 2%",
                    source_snippet="Garantía de mantenimiento 2%",
                    page_from=2,
                    page_to=2,
                    confidence=0.93,
                    extractor_name="deterministic_rules_v1",
                ),
                ExtractedFact(
                    extraction_run_id=extraction_run.id,
                    document_id=doc_1.id,
                    fact_name="item",
                    fact_value="Jeringas",
                    fact_value_text="Jeringas",
                    source_snippet="Ítem jeringas",
                    page_from=4,
                    page_to=4,
                    confidence=0.9,
                    extractor_name="deterministic_rules_v1",
                ),
                SupplierAwardHistory(
                    supplier_tax_id="216684990015",
                    supplier_name=None,
                    supplier_normalized_name=None,
                    buyer_name="ASSE",
                    buyer_normalized_name="ASSE",
                    ocid=tender_1.external_id,
                    award_id="award-graph-1",
                    award_title="Adjudicación parcial",
                    award_status=None,
                    award_date=datetime(2026, 4, 5, 10, 0, tzinfo=timezone.utc),
                    award_document_url="https://example.test/award1.pdf",
                ),
                SupplierAwardHistory(
                    supplier_tax_id="216684990015",
                    supplier_name=None,
                    supplier_normalized_name=None,
                    buyer_name="ASSE",
                    buyer_normalized_name="ASSE",
                    ocid=tender_1.external_id,
                    award_id="award-graph-2",
                    award_title="Adjudicación complementaria",
                    award_status="active",
                    award_date=datetime(2026, 4, 6, 10, 0, tzinfo=timezone.utc),
                    award_document_url="https://example.test/award2.pdf",
                ),
            ]
        )
        session.commit()
    IdentityBackfillService(session_manager).backfill_from_suppliers(apply=True)


def test_graph_service_base_contract_and_types() -> None:
    session_manager = build_session_manager()
    seed_graph_fixture(session_manager)

    service = GraphQueryService(session_manager)
    payload = service.get_procurement_graph(limit=10, depth=2)

    assert payload.meta.source == "postgres"
    assert isinstance(payload.nodes, list)
    assert isinstance(payload.edges, list)
    assert payload.meta.filters["limit"] == 10

    node_types = {node.type for node in payload.nodes}
    edge_types = {edge.type for edge in payload.edges}
    assert "Org" in node_types
    assert "Tender" in node_types
    assert "Document" in node_types
    assert "Supplier" in node_types
    assert "PUBLISHED" in edge_types
    assert "HAS_DOCUMENT" in edge_types


def test_graph_service_returns_empty_contract_when_no_data() -> None:
    session_manager = build_session_manager()
    service = GraphQueryService(session_manager)

    payload = service.get_procurement_graph(limit=5)

    assert payload.nodes == []
    assert payload.edges == []
    assert payload.meta.source == "postgres"
    assert payload.meta.filters["limit"] == 5


def test_graph_service_filters_by_ocid_and_reflects_meta_filters() -> None:
    session_manager = build_session_manager()
    seed_graph_fixture(session_manager)
    service = GraphQueryService(session_manager)

    payload = service.get_procurement_graph(ocid="ocds-uy-graph-1", limit=20)

    assert payload.meta.filters["ocid"] == "ocds-uy-graph-1"
    tender_refs = {node.source_ref for node in payload.nodes if node.type == "Tender"}
    assert tender_refs == {"ocds-uy-graph-1"}


def test_graph_service_deduplicates_nodes_and_edges_on_repeated_relations() -> None:
    session_manager = build_session_manager()
    seed_graph_fixture(session_manager)
    service = GraphQueryService(session_manager)

    payload = service.get_procurement_graph(ocid="ocds-uy-graph-1", depth=2)

    node_ids = [node.id for node in payload.nodes]
    edge_ids = [edge.id for edge in payload.edges]
    assert len(node_ids) == len(set(node_ids))
    assert len(edge_ids) == len(set(edge_ids))

    bid_by_edges = [edge for edge in payload.edges if edge.type == "BID_BY"]
    assert len(bid_by_edges) == 1
    supplier_nodes = [node for node in payload.nodes if node.type == "Supplier"]
    assert supplier_nodes[0].meta["entity_id"]
    assert supplier_nodes[0].meta["supplier_view_id"]


def test_graph_service_handles_missing_labels_with_defaults() -> None:
    session_manager = build_session_manager()
    seed_graph_fixture(session_manager)
    service = GraphQueryService(session_manager)

    payload = service.get_procurement_graph(ocid="ocds-uy-graph-1", depth=2)

    document_labels = [node.label for node in payload.nodes if node.type == "Document"]
    supplier_labels = [node.label for node in payload.nodes if node.type == "Supplier"]
    award_statuses = [node.status for node in payload.nodes if node.type == "Award"]

    assert "pliego_1.pdf" in document_labels  # title None -> fallback file_name
    assert "216684990015" in supplier_labels  # supplier_name None -> fallback tax id
    assert "recorded" in award_statuses  # award_status None -> fallback


def test_graph_service_supports_focus_node_expansion_and_provenance() -> None:
    session_manager = build_session_manager()
    seed_graph_fixture(session_manager)
    service = GraphQueryService(session_manager)

    document_id = None
    with session_manager.session() as session:
        document_id = session.scalars(
            select(Document.id).where(Document.file_name == "pliego_1.pdf")
        ).first()

    payload = service.get_procurement_graph(
        focus_node_id=f"document:{document_id}",
        radius=2,
        limit=10,
        depth=1,
    )

    assert payload.meta.filters["focus_node_id"] == f"document:{document_id}"
    assert payload.meta.filters["radius"] == 2
    assert payload.meta.filters["depth"] == 2

    document_node = next(node for node in payload.nodes if node.id == f"document:{document_id}")
    assert document_node.meta["section_label"] == "Garantias"
    assert document_node.meta["snippet"].startswith("Garantia de mantenimiento")

    evidence_node = next(node for node in payload.nodes if node.type in {"Rule", "Evidence"})
    assert evidence_node.meta["source_snippet"]
    assert evidence_node.meta["document_title"] == "pliego_1.pdf"
    assert evidence_node.meta["confidence"] is not None


def test_graph_service_filters_supplier_via_identity_resolution() -> None:
    session_manager = build_session_manager()
    seed_graph_fixture(session_manager)
    service = GraphQueryService(session_manager)

    payload = service.get_procurement_graph(supplier_rut="21.668.499-0015", depth=2, limit=20)

    supplier_nodes = [node for node in payload.nodes if node.type == "Supplier"]
    assert len(supplier_nodes) == 1
    assert supplier_nodes[0].meta["tax_id"] == "216684990015"
    assert supplier_nodes[0].meta["entity_id"]
    assert payload.meta.filters["entity_id"] == supplier_nodes[0].meta["entity_id"]
