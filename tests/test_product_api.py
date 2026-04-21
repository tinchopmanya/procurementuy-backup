from __future__ import annotations

from contextlib import contextmanager
from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.dependencies import product as product_dependencies
from app.dependencies import workspace as workspace_dependencies
from app.main import create_app
from app.schemas.product import ProductIntelligenceOverviewConcentration
from app.services.product_alerts import ProductAlertService
from app.services.product import ProductTenderQueryService
from app.services.workspace import WorkspaceBoundaryService
from procurement_db.base import Base
from procurement_db.models import (
    DgiCertificateCheck,
    Document,
    DocumentSegment,
    DocumentPageText,
    ExtractedFact,
    ExtractionRun,
    Supplier,
    SupplierAwardHistory,
    Tender,
    TenderScore,
    Workspace,
    WorkspaceMember,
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


def seed_product_fixture(session_manager: StubSessionManager) -> None:
    with session_manager.session() as session:
        tender_1 = Tender(
            external_id="arce-current-calls:product-1",
            title="Compra de insumos medicos",
            summary="Llamado de prueba para producto",
            status="active",
            procurement_method="LP",
            source_record_id="1001",
            published_at=datetime(2026, 4, 12, 10, 0, tzinfo=UTC),
            closing_at=datetime(2026, 4, 20, 15, 0, tzinfo=UTC),
        )
        tender_2 = Tender(
            external_id="arce-current-calls:product-2",
            title="Compra de software",
            summary="Segundo llamado de prueba",
            status="planning",
            procurement_method="CD",
            source_record_id="1002",
            published_at=datetime(2026, 4, 10, 9, 0, tzinfo=UTC),
            closing_at=datetime(2026, 4, 18, 12, 0, tzinfo=UTC),
        )
        session.add_all([tender_1, tender_2])
        session.flush()

        extraction_run = ExtractionRun(
            extractor_name="deterministic_rules_v1",
            status="completed",
            started_at=datetime(2026, 4, 12, 11, 0, tzinfo=UTC),
            finished_at=datetime(2026, 4, 12, 11, 1, tzinfo=UTC),
            documents_seen=1,
            facts_written=1,
        )
        session.add(extraction_run)
        session.flush()

        session.add_all(
            [
                Supplier(
                    tax_id="216684990015",
                    name="ACME Salud SA",
                    normalized_name="ACME SALUD SA",
                    identity_source="rupe",
                    rupe_status="active",
                    rupe_updated_at=datetime(2026, 4, 11, 8, 0, tzinfo=UTC),
                    dgi_cert_status="valid",
                    dgi_checked_at=datetime(2026, 4, 11, 9, 0, tzinfo=UTC),
                ),
                TenderScore(
                    tender_id=tender_1.id,
                    scorer_name="deterministic_v1",
                    opportunity_score=82.5,
                    opportunity_bucket="follow",
                    risk_score=21.0,
                    risk_bucket="low",
                    reasons_json=[],
                    scored_at=datetime(2026, 4, 12, 12, 0, tzinfo=UTC),
                ),
                Document(
                    tender_id=tender_1.id,
                    document_type="pliego",
                    file_name="pliego_1.pdf",
                    title="Pliego principal",
                    source_url="https://example.test/pliego_1.pdf",
                    storage_path="docs/pliego_1.pdf",
                    sha256="1" * 64,
                    mime_type="application/pdf",
                    downloaded_at=datetime(2026, 4, 12, 12, 5, tzinfo=UTC),
                    text_extraction_status="completed",
                ),
                Document(
                    tender_id=tender_1.id,
                    document_type="aclaracion",
                    file_name="anexo_1.pdf",
                    title="Anexo",
                    source_url="https://example.test/anexo_1.pdf",
                    storage_path="docs/anexo_1.pdf",
                    sha256="2" * 64,
                    mime_type="application/pdf",
                    downloaded_at=datetime(2026, 4, 12, 12, 10, tzinfo=UTC),
                    text_extraction_status="pending",
                ),
            ]
        )
        session.flush()
        supplier = session.scalar(select(Supplier).where(Supplier.tax_id == "216684990015"))
        assert supplier is not None
        document = session.scalar(select(Document).where(Document.tender_id == tender_1.id, Document.file_name == "pliego_1.pdf"))
        assert document is not None
        session.add_all(
            [
                DgiCertificateCheck(
                    supplier_id=supplier.id,
                    tax_id=supplier.tax_id,
                    status="valid",
                    checked_at=datetime(2026, 4, 11, 9, 0, tzinfo=UTC),
                    source_url="https://example.test/dgi/acme",
                ),
                SupplierAwardHistory(
                    supplier_id=supplier.id,
                    supplier_tax_id=supplier.tax_id,
                    supplier_name=supplier.name,
                    supplier_normalized_name=supplier.normalized_name,
                    buyer_name="ASSE",
                    buyer_normalized_name="ASSE",
                    ocid="ocds-uy-001",
                    award_id="award-1",
                    award_title="Adjudicacion de insumos medicos",
                    award_status="active",
                    award_date=datetime(2026, 3, 15, 12, 0, tzinfo=UTC),
                    amount=150000,
                    amount_currency="UYU",
                    amount_uyu=150000,
                    source_url="https://example.test/awards/1",
                ),
                SupplierAwardHistory(
                    supplier_id=supplier.id,
                    supplier_tax_id=supplier.tax_id,
                    supplier_name=supplier.name,
                    supplier_normalized_name=supplier.normalized_name,
                    buyer_name="ASSE",
                    buyer_normalized_name="ASSE",
                    ocid="ocds-uy-002",
                    award_id="award-2",
                    award_title="Compra de insumos medicos hospitalarios",
                    award_status="active",
                    award_date=datetime(2025, 12, 1, 12, 0, tzinfo=UTC),
                    amount=162000,
                    amount_currency="UYU",
                    amount_uyu=162000,
                    source_url="https://example.test/awards/2",
                ),
                SupplierAwardHistory(
                    supplier_tax_id="219999990019",
                    supplier_name="Biomedica Oriental SRL",
                    supplier_normalized_name="BIOMEDICA ORIENTAL SRL",
                    buyer_name="ASSE",
                    buyer_normalized_name="ASSE",
                    ocid="ocds-uy-003",
                    award_id="award-3",
                    award_title="Suministro de insumos medicos para ASSE",
                    award_status="active",
                    award_date=datetime(2025, 10, 20, 12, 0, tzinfo=UTC),
                    amount=171000,
                    amount_currency="UYU",
                    amount_uyu=171000,
                    source_url="https://example.test/awards/3",
                ),
                SupplierAwardHistory(
                    supplier_tax_id="218888880018",
                    supplier_name="Hospitalaria del Plata SAS",
                    supplier_normalized_name="HOSPITALARIA DEL PLATA SAS",
                    buyer_name="ASSE",
                    buyer_normalized_name="ASSE",
                    ocid="ocds-uy-004",
                    award_id="award-4",
                    award_title="Adjudicacion de insumos medicos criticos",
                    award_status="active",
                    award_date=datetime(2025, 8, 5, 12, 0, tzinfo=UTC),
                    amount=158000,
                    amount_currency="UYU",
                    amount_uyu=158000,
                    source_url="https://example.test/awards/4",
                ),
                SupplierAwardHistory(
                    supplier_tax_id="217777770017",
                    supplier_name="Tecnologia Clinica SA",
                    supplier_normalized_name="TECNOLOGIA CLINICA SA",
                    buyer_name="ASSE",
                    buyer_normalized_name="ASSE",
                    ocid="ocds-uy-005",
                    award_id="award-5",
                    award_title="Compra de insumos medicos para hospitales",
                    award_status="active",
                    award_date=datetime(2025, 6, 10, 12, 0, tzinfo=UTC),
                    amount=166500,
                    amount_currency="UYU",
                    amount_uyu=166500,
                    source_url="https://example.test/awards/5",
                ),
                SupplierAwardHistory(
                    supplier_tax_id="217000000011",
                    supplier_name="Software Estatal SAS",
                    supplier_normalized_name="SOFTWARE ESTATAL SAS",
                    buyer_name="AGESIC",
                    buyer_normalized_name="AGESIC",
                    ocid="ocds-uy-006",
                    award_id="award-6",
                    award_title="Servicios de software de gestion",
                    award_status="active",
                    award_date=datetime(2025, 7, 10, 12, 0, tzinfo=UTC),
                    amount=99000,
                    amount_currency="UYU",
                    amount_uyu=99000,
                    source_url="https://example.test/awards/6",
                ),
                DocumentPageText(
                    document_id=document.id,
                    page_number=1,
                    text_content="SECCION I\nOrganismo contratante\nOrganismo: ASSE",
                    extraction_method="pdf_native_pypdf",
                    metadata_json={"section_label": "Organismo contratante"},
                ),
                DocumentPageText(
                    document_id=document.id,
                    page_number=2,
                    text_content="SECCION II\nProveedor adjudicatario\nProveedor adjudicatario: ACME Salud SA RUT 216684990015.\nEntrega en 30 dias.",
                    extraction_method="pdf_native_pypdf",
                    metadata_json={"section_label": "Proveedor adjudicatario"},
                ),
                ExtractedFact(
                    extraction_run_id=extraction_run.id,
                    document_id=document.id,
                    fact_name="organismo",
                    fact_value="ASSE",
                    fact_value_text="ASSE",
                    source_snippet="Organismo: ASSE",
                    page_from=1,
                    page_to=1,
                    confidence=0.95,
                    extractor_name="deterministic_rules_v1",
                ),
                ExtractedFact(
                    extraction_run_id=extraction_run.id,
                    document_id=document.id,
                    fact_name="award_supplier_tax_id",
                    fact_value="216684990015",
                    fact_value_text="216684990015",
                    source_snippet="Proveedor adjudicatario: ACME Salud SA RUT 216684990015",
                    page_from=2,
                    page_to=2,
                    confidence=0.99,
                    extractor_name="deterministic_rules_v1",
                ),
                ExtractedFact(
                    extraction_run_id=extraction_run.id,
                    document_id=document.id,
                    fact_name="award_supplier_name",
                    fact_value="ACME Salud SA",
                    fact_value_text="ACME Salud SA",
                    source_snippet="Proveedor adjudicatario: ACME Salud SA",
                    page_from=2,
                    page_to=2,
                    confidence=0.96,
                    extractor_name="deterministic_rules_v1",
                ),
            ]
        )
        session.commit()


def seed_import_cost_observed_context(
    session_manager: StubSessionManager,
    *,
    tender_external_id: str,
    snippets: list[tuple[int, str]],
) -> None:
    with session_manager.session() as session:
        tender = session.scalar(select(Tender).where(Tender.external_id == tender_external_id))
        assert tender is not None
        document = Document(
            tender_id=tender.id,
            document_type="anexo_tecnico",
            file_name=f"import_context_{tender_external_id.replace(':', '_')}.pdf",
            title="Contexto importador observado",
            source_url=f"https://example.test/{tender_external_id}/import_context.pdf",
            storage_path=f"docs/{tender_external_id}_import_context.pdf",
            sha256=("abc123" + tender_external_id.replace(":", ""))[:64].ljust(64, "f"),
            mime_type="application/pdf",
            downloaded_at=datetime(2026, 4, 13, 12, 0, tzinfo=UTC),
            text_extraction_status="completed",
        )
        session.add(document)
        session.flush()
        session.add_all(
            [
                DocumentPageText(
                    document_id=document.id,
                    page_number=page_number,
                    text_content=text_content,
                    extraction_method="pdf_native_pypdf",
                    metadata_json={"section_label": "Contexto importador"},
                )
                for page_number, text_content in snippets
            ]
        )
        session.commit()


def build_client(session_manager: StubSessionManager) -> TestClient:
    app = create_app()
    app.dependency_overrides[product_dependencies.get_product_tender_query_service] = lambda: ProductTenderQueryService(
        session_manager
    )
    app.dependency_overrides[product_dependencies.get_product_alert_service] = lambda: ProductAlertService(session_manager)
    app.dependency_overrides[workspace_dependencies.get_workspace_boundary_service] = lambda: WorkspaceBoundaryService(
        session_manager
    )
    return TestClient(app)


def test_product_tenders_contract_bootstraps_dev_workspace_context() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/product/tenders")

    assert response.status_code == 200
    payload = response.json()
    assert payload["page"] == 1
    assert payload["per_page"] == 20
    assert payload["total"] == 2
    assert payload["items"][0]["id"] == "arce-current-calls:product-1"
    assert payload["items"][0]["org_id"] == "ASSE"
    assert payload["items"][0]["score_bucket"] == "follow"
    assert payload["items"][0]["docs_count"] == 2

    with session_manager.session() as session:
        workspace = session.scalar(select(Workspace).where(Workspace.slug == "local-dev"))
        member = session.scalar(select(WorkspaceMember).where(WorkspaceMember.auth_subject == "local-dev-user"))

    assert workspace is not None
    assert member is not None
    assert member.role == "admin"


def test_product_tenders_support_basic_filters_without_using_legacy_payload_shape() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/product/tenders?org_id=ASSE&procurement_type=LP&status=active&q=medicos")

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 1
    assert len(payload["items"]) == 1
    item = payload["items"][0]
    assert set(item.keys()) == {
        "id",
        "title",
        "org_id",
        "org_name",
        "procurement_type",
        "published_at",
        "deadline",
        "score_bucket",
        "docs_count",
        "status",
    }


def test_product_tender_detail_contract_is_stable_and_document_focused() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/product/tenders/arce-current-calls:product-1")

    assert response.status_code == 200
    payload = response.json()
    assert payload["id"] == "arce-current-calls:product-1"
    assert payload["org_name"] == "ASSE"
    assert payload["score"]["bucket"] == "follow"
    assert len(payload["documents"]) == 2
    assert any(document["pages"] == 2 and document["parsed"] is True for document in payload["documents"])
    assert payload["items"] == []
    assert payload["source_url"] is None
    assert payload["supplier_summary"] == {
        "rut": "216684990015",
        "name": "ACME Salud SA",
        "link_basis": "fact_tax_id",
        "link_confidence": 0.99,
        "evidence_status": "award_supplier_tax_id",
    }
    assert payload["decision_summary"]["recommendation"] in {"Seguir", "Revisar", "Descartar"}
    assert payload["decision_summary"]["summary"]
    assert payload["coverage_summary"]["documents_total"] == 2
    assert payload["coverage_summary"]["documents_parsed"] == 1
    assert payload["coverage_summary"]["documents_pending"] == 1
    assert payload["coverage_summary"]["important_gaps"]
    assert payload["supplier_snapshot"]["awards_count"] == 3
    assert payload["supplier_snapshot"]["top_orgs"] == ["ASSE"]
    assert 1 <= len(payload["key_facts"]) <= 3
    assert payload["key_facts"][0]["title"]
    assert payload["key_facts"][0]["snippet"]
    assert payload["key_facts"][0]["document_id"]
    assert payload["key_facts"][0]["document_title"]
    assert payload["key_facts"][0]["action_ref"].endswith("&evidence=best")
    assert 1 <= len(payload["key_documents"]) <= 3
    assert payload["key_documents"][0]["priority_reason"]
    assert payload["key_documents"][0]["signals"]
    assert payload["key_documents"][0]["evidence_count"] >= 1
    assert payload["key_documents"][0]["snippet_available"] is True
    assert payload["key_documents"][0]["best_evidence"]["snippet"]
    assert payload["key_documents"][0]["best_evidence"]["evidence_type"] in {"fact", "section_heading", "page_segment", "page_excerpt"}
    assert {item["kind"] for item in payload["next_steps"]} >= {"graph", "documents", "evidence", "supplier"}
    first_document = payload["documents"][0]
    assert {"id", "filename", "pages", "parsed", "title", "document_type"} <= set(first_document.keys())


def test_product_tender_detail_key_documents_degrades_honestly_when_only_weak_document_signal_exists() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/product/tenders/arce-current-calls:product-2")

    assert response.status_code == 200
    payload = response.json()
    assert payload["key_documents"] == []
    assert payload["key_facts"] == []
    assert payload["coverage_summary"]["documents_total"] == 0


def test_product_tender_detail_key_document_best_evidence_degrades_honestly_for_unparsed_document() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/product/tenders/arce-current-calls:product-1")

    assert response.status_code == 200
    payload = response.json()
    pending_docs = [item for item in payload["key_documents"] if item["parsed"] is False]
    if pending_docs:
        assert pending_docs[0]["best_evidence"]["snippet"] is None
        assert pending_docs[0]["best_evidence"]["insufficient_reason"] == "document_not_parsed"


def test_product_tender_detail_limits_key_documents_to_top_three() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    with session_manager.session() as session:
        tender = session.scalar(select(Tender).where(Tender.external_id == "arce-current-calls:product-1"))
        assert tender is not None
        session.add_all(
            [
                Document(
                    tender_id=tender.id,
                    document_type="anexo",
                    file_name="extra_1.pdf",
                    title="Extra 1",
                    source_url="https://example.test/extra_1.pdf",
                    storage_path="docs/extra_1.pdf",
                    sha256="3" * 64,
                    mime_type="application/pdf",
                    downloaded_at=datetime(2026, 4, 12, 12, 15, tzinfo=UTC),
                    text_extraction_status="completed",
                ),
                Document(
                    tender_id=tender.id,
                    document_type="anexo",
                    file_name="extra_2.pdf",
                    title="Extra 2",
                    source_url="https://example.test/extra_2.pdf",
                    storage_path="docs/extra_2.pdf",
                    sha256="4" * 64,
                    mime_type="application/pdf",
                    downloaded_at=datetime(2026, 4, 12, 12, 16, tzinfo=UTC),
                    text_extraction_status="pending",
                ),
            ]
        )
        session.commit()

    response = client.get("/api/v1/product/tenders/arce-current-calls:product-1")

    assert response.status_code == 200
    payload = response.json()
    assert len(payload["documents"]) == 4
    assert len(payload["key_documents"]) == 3
    assert len(payload["key_facts"]) <= 3


def test_product_document_summary_is_evidence_first_and_traceable() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    with session_manager.session() as session:
        document = session.scalar(select(Document).where(Document.file_name == "pliego_1.pdf"))
        assert document is not None

    response = client.get(f"/api/v1/product/documents/{document.id}/summary")

    assert response.status_code == 200
    payload = response.json()
    assert "summary" in payload
    assert payload["key_facts"]
    assert all(item["snippet"] for item in payload["key_facts"])
    assert all(0 <= item["confidence"] <= 1 for item in payload["key_facts"])
    assert payload["insufficient_evidence_reason"] is None
    assert payload["key_facts"][0]["evidence_rank"] == 1
    assert payload["key_facts"][0]["evidence_type"] in {"fact", "section_heading", "page_segment", "page_excerpt"}
    assert "retrieval_score" in payload["key_facts"][0]
    assert "match_signals" in payload["key_facts"][0]
    assert payload["key_facts"][0]["segment_source"] in {"document_segment", "extracted_fact", "document_page_text"}
    assert "grounding_group_id" in payload["key_facts"][0]
    assert "page_window" in payload["key_facts"][0]
    assert "grounding_reason" in payload["key_facts"][0]
    assert "segment_id" in payload["key_facts"][0]
    assert "page_from" in payload["key_facts"][0]
    assert "page_to" in payload["key_facts"][0]


def test_product_document_ask_returns_answer_and_evidence_for_supported_question() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    with session_manager.session() as session:
        document = session.scalar(select(Document).where(Document.file_name == "pliego_1.pdf"))
        assert document is not None

    response = client.post(
        f"/api/v1/product/documents/{document.id}/ask",
        json={"question": "Que proveedor adjudicatario aparece en el documento?"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert "ACME Salud SA" in payload["answer"]
    assert payload["evidence"]
    assert all(item["snippet"] for item in payload["evidence"])
    assert all(item["page"] >= 1 for item in payload["evidence"])
    assert payload["insufficient_evidence_reason"] is None
    assert payload["evidence"][0]["evidence_rank"] == 1
    assert payload["evidence"][0]["section_label"] in {"Proveedor adjudicatario", "Proveedor detectado"}
    assert payload["evidence"][0]["evidence_type"] in {"fact", "section_heading", "page_segment", "page_excerpt"}
    assert "retrieval_score" in payload["evidence"][0]
    assert "match_signals" in payload["evidence"][0]
    assert payload["evidence"][0]["segment_source"] in {"document_segment", "extracted_fact", "document_page_text"}
    assert "grounding_group_id" in payload["evidence"][0]
    assert "page_window" in payload["evidence"][0]
    assert "grounding_reason" in payload["evidence"][0]
    assert "segment_id" in payload["evidence"][0]
    assert "segment_type" in payload["evidence"][0]


def test_product_document_summary_uses_persisted_segments_when_available() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    with session_manager.session() as session:
        document = session.scalar(select(Document).where(Document.file_name == "pliego_1.pdf"))
        assert document is not None
        session.add_all(
            [
                DocumentSegment(
                    document_id=document.id,
                    page_from=2,
                    page_to=2,
                    segment_order=0,
                    segment_type="section_heading",
                    section_label="Proveedor adjudicatario",
                    text_content="Proveedor adjudicatario",
                    metadata_json={"confidence_hint": 0.88},
                ),
                DocumentSegment(
                    document_id=document.id,
                    page_from=2,
                    page_to=2,
                    segment_order=1,
                    segment_type="page_segment",
                    section_label="Proveedor adjudicatario",
                    text_content="Proveedor adjudicatario: ACME Salud SA RUT 216684990015.",
                    metadata_json={"confidence_hint": 0.9},
                ),
            ]
        )
        session.commit()

    response = client.get(f"/api/v1/product/documents/{document.id}/summary")

    assert response.status_code == 200
    payload = response.json()
    assert any(item["segment_id"] for item in payload["key_facts"] if item["evidence_type"] != "fact")
    assert any(item["segment_source"] == "document_segment" for item in payload["key_facts"])


def test_product_document_summary_exposes_grouped_grounding_for_adjacent_section_segments() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    with session_manager.session() as session:
        document = session.scalar(select(Document).where(Document.file_name == "pliego_1.pdf"))
        assert document is not None
        session.add(
            DocumentPageText(
                document_id=document.id,
                page_number=3,
                text_content="SECCION II\nProveedor adjudicatario\nEntrega en 30 dias y coordinacion de recepcion.",
                extraction_method="pdf_native_pypdf",
                metadata_json={"section_label": "Proveedor adjudicatario"},
            )
        )
        session.add_all(
            [
                DocumentSegment(
                    document_id=document.id,
                    page_from=2,
                    page_to=2,
                    segment_order=0,
                    segment_type="section_heading",
                    section_label="Proveedor adjudicatario",
                    text_content="Proveedor adjudicatario",
                    metadata_json={"confidence_hint": 0.86},
                ),
                DocumentSegment(
                    document_id=document.id,
                    page_from=2,
                    page_to=2,
                    segment_order=1,
                    segment_type="page_segment",
                    section_label="Proveedor adjudicatario",
                    text_content="Proveedor adjudicatario: ACME Salud SA RUT 216684990015.",
                    metadata_json={"confidence_hint": 0.9},
                ),
                DocumentSegment(
                    document_id=document.id,
                    page_from=3,
                    page_to=3,
                    segment_order=2,
                    segment_type="page_segment",
                    section_label="Proveedor adjudicatario",
                    text_content="Entrega en 30 dias y coordinacion de recepcion.",
                    metadata_json={"confidence_hint": 0.82},
                ),
            ]
        )
        session.commit()

    response = client.get(f"/api/v1/product/documents/{document.id}/summary")

    assert response.status_code == 200
    payload = response.json()
    grouped = [item for item in payload["key_facts"] if item["grounding_group_id"]]
    assert grouped
    assert any(item["page_window"] == "2-3" for item in grouped)
    assert any(item["support_span"] and item["support_span"] >= 2 for item in grouped)


def test_product_document_ask_is_honest_when_there_is_not_enough_support() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    with session_manager.session() as session:
        document = session.scalar(select(Document).where(Document.file_name == "pliego_1.pdf"))
        assert document is not None

    response = client.post(
        f"/api/v1/product/documents/{document.id}/ask",
        json={"question": "Cual es la garantia economica exigida?"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["answer"] == "No hay evidencia suficiente en este documento para responder esa pregunta."
    assert payload["evidence"]
    assert payload["evidence"][0]["page"] >= 1
    assert payload["insufficient_evidence_reason"] in {
        "weak_match",
        "no_matching_evidence",
        "only_page_fallback_available",
        "generic_or_noisy_evidence",
        "ungrounded_or_isolated_evidence",
    }


def test_product_document_ask_prefers_organismo_fact_and_section_over_generic_page_excerpt() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    with session_manager.session() as session:
        document = session.scalar(select(Document).where(Document.file_name == "pliego_1.pdf"))
        assert document is not None

    response = client.post(
        f"/api/v1/product/documents/{document.id}/ask",
        json={"question": "Que organismo aparece en este documento?"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert "ASSE" in payload["answer"]
    assert payload["evidence"][0]["section_label"] == "Organismo"
    assert payload["evidence"][0]["evidence_type"] == "fact"
    assert payload["evidence"][0]["segment_source"] == "extracted_fact"


def test_product_document_ask_keeps_fact_priority_even_when_persisted_segments_exist() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    with session_manager.session() as session:
        document = session.scalar(select(Document).where(Document.file_name == "pliego_1.pdf"))
        assert document is not None
        session.add_all(
            [
                DocumentSegment(
                    document_id=document.id,
                    page_from=2,
                    page_to=2,
                    segment_order=0,
                    segment_type="section_heading",
                    section_label="Proveedor adjudicatario",
                    text_content="Proveedor adjudicatario",
                    metadata_json={"confidence_hint": 0.88},
                ),
                DocumentSegment(
                    document_id=document.id,
                    page_from=2,
                    page_to=2,
                    segment_order=1,
                    segment_type="page_segment",
                    section_label="Proveedor adjudicatario",
                    text_content="Proveedor adjudicatario: ACME Salud SA RUT 216684990015.",
                    metadata_json={"confidence_hint": 0.9},
                ),
            ]
        )
        session.commit()

    response = client.post(
        f"/api/v1/product/documents/{document.id}/ask",
        json={"question": "Que proveedor adjudicatario aparece en el documento?"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert "ACME Salud SA" in payload["answer"]
    assert payload["evidence"][0]["segment_source"] == "extracted_fact"
    assert "question_fact_match" in payload["evidence"][0]["match_signals"]


def test_product_document_ask_prefers_persisted_segments_over_page_fallback_for_non_fact_question() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    with session_manager.session() as session:
        document = session.scalar(select(Document).where(Document.file_name == "pliego_1.pdf"))
        assert document is not None
        session.add_all(
            [
                DocumentSegment(
                    document_id=document.id,
                    page_from=2,
                    page_to=2,
                    segment_order=0,
                    segment_type="page_segment",
                    section_label="Proveedor adjudicatario",
                    text_content="Entrega en 30 dias.",
                    metadata_json={"confidence_hint": 0.82},
                ),
            ]
        )
        session.commit()

    response = client.post(
        f"/api/v1/product/documents/{document.id}/ask",
        json={"question": "Que plazo de entrega aparece en el documento?"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["evidence"]
    assert payload["evidence"][0]["segment_source"] == "document_segment"
    assert "segment_priority" in payload["evidence"][0]["match_signals"]


def test_product_document_ask_grounds_fact_with_nearby_section_support() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    with session_manager.session() as session:
        document = session.scalar(select(Document).where(Document.file_name == "pliego_1.pdf"))
        assert document is not None
        session.add_all(
            [
                DocumentSegment(
                    document_id=document.id,
                    page_from=2,
                    page_to=2,
                    segment_order=0,
                    segment_type="section_heading",
                    section_label="Proveedor adjudicatario",
                    text_content="Proveedor adjudicatario",
                    metadata_json={"confidence_hint": 0.88},
                ),
                DocumentSegment(
                    document_id=document.id,
                    page_from=2,
                    page_to=2,
                    segment_order=1,
                    segment_type="page_segment",
                    section_label="Proveedor adjudicatario",
                    text_content="Proveedor adjudicatario: ACME Salud SA RUT 216684990015.",
                    metadata_json={"confidence_hint": 0.9},
                ),
            ]
        )
        session.commit()

    response = client.post(
        f"/api/v1/product/documents/{document.id}/ask",
        json={"question": "Que proveedor adjudicatario aparece en el documento?"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["evidence"][0]["segment_source"] == "extracted_fact"
    assert payload["evidence"][0]["grounding_group_id"]
    assert payload["evidence"][0]["grounding_reason"] == "fact_with_local_support"
    assert payload["evidence"][0]["support_span"] >= 2


def test_product_document_summary_uses_section_labels_to_order_evidence() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    with session_manager.session() as session:
        document = session.scalar(select(Document).where(Document.file_name == "pliego_1.pdf"))
        assert document is not None

    response = client.get(f"/api/v1/product/documents/{document.id}/summary")

    assert response.status_code == 200
    payload = response.json()
    assert payload["key_facts"][0]["section_label"] in {"RUT detectado", "Proveedor detectado", "Organismo"}
    assert payload["key_facts"][0]["evidence_type"] == "fact"


def test_product_filters_options_returns_distinct_orgs_procurement_types_and_statuses() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/product/filters/options")

    assert response.status_code == 200
    payload = response.json()
    assert {"id": "ASSE", "name": "ASSE"} in payload["orgs"]
    assert {"code": "LP", "label": "LP"} in payload["procurement_types"]
    assert {"code": "active", "label": "active"} in payload["statuses"]


def test_product_supplier_profile_contract_is_stable_and_degrades_missing_supplier_grade_fields_honestly() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/product/suppliers/21.668.499-0015/profile")

    assert response.status_code == 200
    payload = response.json()
    assert payload["rut"] == "216684990015"
    assert payload["name"] == "ACME Salud SA"
    assert payload["aliases"] == []
    assert payload["registrations"]["rupe"]["status"] == "active"
    assert payload["registrations"]["dgi"]["status"] == "valid"
    assert payload["registrations"]["bcu"]["status"] == "not_available"
    assert payload["awards_count"] == 3
    assert payload["top_orgs"] == [{"org_name": "ASSE", "count": 3}]
    assert payload["top_rubros"] == []
    assert {item["tender_id"] for item in payload["recent_awards"]} >= {
        "ocds-uy-001",
        "ocds-uy-002",
    }
    assert payload["historical_amount_uyu"] == 312000.0
    assert payload["evidence_summary"]["coverage"] in {"high", "medium"}
    assert any("rubros" in note.lower() for note in payload["evidence_summary"]["notes"])


def test_product_award_price_benchmark_service_returns_strong_benchmark_when_sample_is_large_and_same_org() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    service = ProductTenderQueryService(session_manager)
    workspace_context = WorkspaceBoundaryService(session_manager).resolve_product_context()

    payload = service.get_award_price_benchmark(
        "arce-current-calls:product-1",
        workspace_context=workspace_context,
    )

    assert payload.coverage.coverage == "strong"
    assert payload.benchmark_summary.sample_size >= 5
    assert payload.benchmark_summary.reference_award_price is not None
    assert payload.benchmark_summary.min_price <= payload.benchmark_summary.median_price <= payload.benchmark_summary.max_price
    assert payload.coverage.same_organization_matches >= 5
    assert payload.actions.product_v2_href == "/product-v2/#/tenders/arce-current-calls:product-1"
    assert not hasattr(payload, "recommendation")


def test_product_award_price_benchmark_service_degrades_to_partial_when_filtered_to_small_supplier_sample() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    service = ProductTenderQueryService(session_manager)
    workspace_context = WorkspaceBoundaryService(session_manager).resolve_product_context()

    payload = service.get_award_price_benchmark(
        "arce-current-calls:product-1",
        workspace_context=workspace_context,
        supplier_tax_id="21.668.499-0015",
    )

    assert payload.coverage.coverage == "partial"
    assert payload.benchmark_summary.sample_size == 2
    assert payload.actions.supplier_v2_href == "/supplier-v2/?rut=216684990015&mode=live"
    assert any("supplier_tax_id" in note for note in payload.coverage.notes)
    assert any("Muestra historica acotada" in warning for warning in payload.warnings)


def test_product_award_price_benchmark_endpoint_returns_insufficient_payload_for_unmatched_tender_context() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/product/award-price-benchmark?tender_id=arce-current-calls:product-2")

    assert response.status_code == 200
    payload = response.json()
    assert payload["coverage"]["coverage"] == "insufficient"
    assert payload["benchmark_summary"]["sample_size"] == 0
    assert payload["historical_series"] == []
    assert any("No hay adjudicaciones historicas comparables suficientes" in warning for warning in payload["warnings"])
    assert "recommendation" not in payload


def test_product_award_price_benchmark_endpoint_contract_is_read_only_and_stable() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/product/award-price-benchmark?tender_id=arce-current-calls:product-1&window_months=24")

    assert response.status_code == 200
    payload = response.json()
    assert set(payload.keys()) == {"meta", "benchmark_summary", "historical_series", "coverage", "warnings", "actions"}
    assert payload["meta"]["benchmark_scope"] == "historical_awards"
    assert payload["benchmark_summary"]["data_quality"] in {"strong", "partial", "insufficient"}
    assert payload["benchmark_summary"]["comparability"] in {"strong", "partial", "insufficient"}
    assert payload["actions"]["product_v2_href"] == "/product-v2/#/tenders/arce-current-calls:product-1"


def test_product_import_cost_estimator_endpoint_returns_strong_proxy_when_document_context_has_ncm_origin_and_multiple_usd_refs() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    seed_import_cost_observed_context(
        session_manager,
        tender_external_id="arce-current-calls:product-1",
        snippets=[
            (3, "NCM 9018.90.99. Origen China. Precio FOB unitario USD 1750."),
            (4, "Referencia CIF USD 1890 por unidad para equipo equivalente."),
            (5, "Oferta importada. Origen China. FOB USD 1650 sujeto a volumen."),
        ],
    )
    client = build_client(session_manager)

    response = client.get("/api/v1/product/import-cost-estimator?tender_id=arce-current-calls:product-1")

    assert response.status_code == 200
    payload = response.json()
    assert payload["meta"]["proxy_scope"] == "tender_document_context"
    assert payload["cost_proxy_summary"]["confidence"] == "strong"
    assert payload["cost_proxy_summary"]["sample_size"] == 3
    assert payload["cost_proxy_summary"]["ncm_codes"] == ["9018.90.99"]
    assert payload["cost_proxy_summary"]["origin_countries"] == ["China"]
    assert payload["coverage"]["coverage"] == "strong"
    assert len(payload["reference_series"]) == 3
    assert payload["reference_series"][0]["source_type"] in {"document_page_text", "extracted_fact"}
    assert "costo landed exacto" in " ".join(payload["disclaimers"]).lower()


def test_product_import_cost_estimator_endpoint_degrades_to_partial_when_only_one_usd_reference_exists() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    seed_import_cost_observed_context(
        session_manager,
        tender_external_id="arce-current-calls:product-1",
        snippets=[
            (3, "Origen China. Referencia FOB USD 1750 para equipo importado."),
        ],
    )
    client = build_client(session_manager)

    response = client.get("/api/v1/product/import-cost-estimator?tender_id=arce-current-calls:product-1")

    assert response.status_code == 200
    payload = response.json()
    assert payload["cost_proxy_summary"]["confidence"] == "partial"
    assert payload["cost_proxy_summary"]["sample_size"] == 1
    assert payload["coverage"]["coverage"] == "partial"
    assert any("proxy exploratorio" in warning for warning in payload["warnings"])


def test_product_import_cost_estimator_endpoint_returns_insufficient_when_no_import_context_is_visible() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/product/import-cost-estimator?tender_id=arce-current-calls:product-2")

    assert response.status_code == 200
    payload = response.json()
    assert payload["cost_proxy_summary"]["confidence"] == "insufficient"
    assert payload["cost_proxy_summary"]["sample_size"] == 0
    assert payload["reference_series"] == []
    assert any("No hay documentos asociados" in warning for warning in payload["warnings"])


def test_product_pricing_intelligence_endpoint_returns_rich_signal_when_benchmark_and_import_proxy_are_available() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    seed_import_cost_observed_context(
        session_manager,
        tender_external_id="arce-current-calls:product-1",
        snippets=[
            (3, "NCM 9018.90.99. Origen China. Precio FOB unitario USD 1750."),
            (4, "Referencia CIF USD 1890 por unidad para equipo equivalente."),
            (5, "Oferta importada. Origen China. FOB USD 1650 sujeto a volumen."),
        ],
    )
    client = build_client(session_manager)

    response = client.get("/api/v1/product/pricing-intelligence?tender_id=arce-current-calls:product-1&window_months=24")

    assert response.status_code == 200
    payload = response.json()
    assert payload["pricing_summary"]["confidence"] == "strong"
    assert payload["benchmark_context"]["coverage"] == "strong"
    assert payload["import_cost_context"]["coverage"] == "strong"
    assert payload["coverage"]["coverage"] == "strong"
    assert "award_price_benchmark" in payload["meta"]["sources_used"]
    assert "import_cost_proxy" in payload["meta"]["sources_used"]
    assert payload["concentration_context"]["sample_size"] >= 5
    assert "deberias ofertar" not in str(payload).lower()


def test_product_pricing_intelligence_endpoint_degrades_to_partial_when_only_benchmark_supports_the_reading() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/product/pricing-intelligence?tender_id=arce-current-calls:product-1")

    assert response.status_code == 200
    payload = response.json()
    assert payload["pricing_summary"]["confidence"] == "partial"
    assert payload["benchmark_context"]["coverage"] == "strong"
    assert payload["import_cost_context"]["coverage"] == "insufficient"
    assert any("contexto importador" in warning.lower() for warning in payload["warnings"])


def test_product_pricing_intelligence_endpoint_returns_insufficient_when_no_comparable_signals_exist() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/product/pricing-intelligence?tender_id=arce-current-calls:product-2")

    assert response.status_code == 200
    payload = response.json()
    assert payload["pricing_summary"]["confidence"] == "insufficient"
    assert payload["benchmark_context"]["coverage"] == "insufficient"
    assert payload["import_cost_context"]["coverage"] == "insufficient"
    assert payload["coverage"]["coverage"] == "insufficient"
    assert any("No hay benchmark historico" in warning for warning in payload["warnings"])


def test_product_intelligence_overview_endpoint_returns_rich_payload_when_pricing_and_import_context_are_available() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    seed_import_cost_observed_context(
        session_manager,
        tender_external_id="arce-current-calls:product-1",
        snippets=[
            (3, "NCM 9018.90.99. Origen China. Precio FOB unitario USD 1750."),
            (4, "Referencia CIF USD 1890 por unidad para equipo equivalente."),
            (5, "Oferta importada. Origen China. FOB USD 1650 sujeto a volumen."),
        ],
    )
    client = build_client(session_manager)

    response = client.get("/api/v1/product/intelligence-overview?tender_id=arce-current-calls:product-1&window_months=24")

    assert response.status_code == 200
    payload = response.json()
    assert payload["coverage"]["coverage"] == "strong"
    assert payload["pricing_intelligence"]["confidence"] == "strong"
    assert payload["award_price_benchmark"]["sample_size"] >= 5
    assert payload["import_cost_proxy"]["sample_size"] == 3
    assert payload["deep_links"]["pricing_intelligence_href"].startswith("/pricing-intelligence-v1/")
    assert payload["deep_links"]["award_price_benchmark_href"].startswith("/award-price-benchmark-v1/")
    assert payload["deep_links"]["import_cost_estimator_href"].startswith("/import-cost-estimator-v1/")


def test_product_intelligence_overview_endpoint_degrades_to_partial_when_only_pricing_signal_is_strong() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/product/intelligence-overview?tender_id=arce-current-calls:product-1")

    assert response.status_code == 200
    payload = response.json()
    assert payload["coverage"]["coverage"] == "partial"
    assert payload["pricing_intelligence"]["confidence"] == "partial"
    assert payload["award_price_benchmark"]["coverage"] == "strong"
    assert payload["import_cost_proxy"]["coverage"] == "insufficient"
    assert "Hay contexto observable parcial" in payload["opportunity_overview"]["summary"]
    assert "senales visibles" in payload["opportunity_overview"]["summary"]
    assert any("importador" in warning.lower() or "import" in warning.lower() for warning in payload["warnings"])


def test_product_intelligence_overview_endpoint_returns_insufficient_when_context_is_weak() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/product/intelligence-overview?tender_id=arce-current-calls:product-2")

    assert response.status_code == 200
    payload = response.json()
    assert payload["coverage"]["coverage"] == "insufficient"
    assert payload["pricing_intelligence"]["confidence"] == "insufficient"
    assert payload["award_price_benchmark"]["coverage"] == "insufficient"
    assert payload["import_cost_proxy"]["coverage"] == "insufficient"
    assert payload["risk_radar"]["coverage"] == "insufficient"
    assert "contexto observable sigue siendo insuficiente" in payload["opportunity_overview"]["summary"].lower()
    assert any("coverage documental" in note.lower() for note in payload["coverage"]["notes"])


def test_product_service_builds_reusable_observable_intelligence_overview_contract() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    seed_import_cost_observed_context(
        session_manager,
        tender_external_id="arce-current-calls:product-1",
        snippets=[
            (3, "NCM 9018.90.99. Origen China. Precio FOB unitario USD 1750."),
            (4, "Referencia CIF USD 1890 por unidad para equipo equivalente."),
        ],
    )
    service = ProductTenderQueryService(session_manager)
    workspace_context = WorkspaceBoundaryService(session_manager).resolve_product_context()

    tender_detail = service.get_tender("arce-current-calls:product-1", workspace_context=workspace_context)
    pricing = service.get_pricing_intelligence(
        "arce-current-calls:product-1",
        workspace_context=workspace_context,
        window_months=24,
    )
    benchmark = service._summarize_intelligence_benchmark(pricing)
    concentration = service._build_pricing_concentration_context(
        benchmark=service.get_award_price_benchmark(
            "arce-current-calls:product-1",
            workspace_context=workspace_context,
            organization_name=pricing.meta.organization_name,
            window_months=24,
        )
    )
    overview_concentration = ProductIntelligenceOverviewConcentration(
        coverage=concentration.coverage,
        level=concentration.coverage,
        top_1_share=concentration.top_1_share,
        top_3_share=concentration.top_3_share,
        supplier_count=concentration.supplier_count,
        notes=list(concentration.notes),
    )
    import_cost = service._summarize_intelligence_import_cost(pricing)
    risk = service._summarize_intelligence_risk(tender_detail)
    coverage = service._classify_intelligence_overview_coverage(
        pricing_coverage=pricing.coverage.coverage,
        risk_coverage=risk.coverage,
    )

    observable = service._build_observable_intelligence_overview(
        tender_detail=tender_detail,
        pricing=pricing,
        benchmark=benchmark,
        concentration=overview_concentration,
        import_cost=import_cost,
        risk=risk,
        coverage=coverage,
        window_months=24,
    )

    assert observable.confidence_level == "strong"
    assert observable.coverage.coverage == "strong"
    assert {block.key for block in observable.blocks} == {
        "pricing_intelligence",
        "award_price_benchmark",
        "risk_radar",
        "competitor_concentration",
        "import_cost_proxy",
    }
    risk_block = next(block for block in observable.blocks if block.key == "risk_radar")
    assert risk_block.signals
    assert any(link.key == "pricing_intelligence" for link in observable.deep_links)
    assert any(action.key == "product_v2" for action in observable.actions)


def test_product_intelligence_overview_exposes_compact_document_coverage_signal_for_main_detail() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/product/intelligence-overview?tender_id=arce-current-calls:product-1")

    assert response.status_code == 200
    payload = response.json()
    assert "documents_pending" in payload["risk_radar"]["key_signals"]
    assert "partial_extraction" in payload["risk_radar"]["key_signals"]


def test_product_intelligence_overview_clears_compact_document_coverage_signal_when_documents_are_complete() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    with session_manager.session() as session:
        pending_doc = session.scalar(select(Document).where(Document.file_name == "anexo_1.pdf"))
        assert pending_doc is not None
        pending_doc.text_extraction_status = "completed"
        session.commit()
    client = build_client(session_manager)

    response = client.get("/api/v1/product/intelligence-overview?tender_id=arce-current-calls:product-1")

    assert response.status_code == 200
    payload = response.json()
    assert "documents_pending" not in payload["risk_radar"]["key_signals"]
    assert "partial_extraction" not in payload["risk_radar"]["key_signals"]


def test_product_risk_radar_endpoint_returns_traceable_operational_signal() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    with session_manager.session() as session:
        document = session.scalar(select(Document).where(Document.file_name == "pliego_1.pdf"))
        extraction_run = session.scalar(select(ExtractionRun).where(ExtractionRun.extractor_name == "deterministic_rules_v1"))
        assert document is not None
        assert extraction_run is not None
        session.add_all(
            [
                ExtractedFact(
                    extraction_run_id=extraction_run.id,
                    document_id=document.id,
                    fact_name="guarantee_amount",
                    fact_value="5%",
                    fact_value_text="Garantia de mantenimiento de oferta del 5%",
                    source_snippet="Garantia de mantenimiento de oferta del 5%.",
                    page_from=3,
                    page_to=3,
                    confidence=0.91,
                    extractor_name="deterministic_rules_v1",
                ),
                ExtractedFact(
                    extraction_run_id=extraction_run.id,
                    document_id=document.id,
                    fact_name="penalty_clause",
                    fact_value="multa diaria",
                    fact_value_text="Se aplicaran multas diarias por incumplimiento.",
                    source_snippet="Se aplicaran multas diarias por incumplimiento.",
                    page_from=4,
                    page_to=4,
                    confidence=0.88,
                    extractor_name="deterministic_rules_v1",
                ),
            ]
        )
        session.commit()
    client = build_client(session_manager)

    response = client.get("/api/v1/product/risk-radar?tender_id=arce-current-calls:product-1")

    assert response.status_code == 200
    payload = response.json()
    assert payload["items"]
    assert payload["items"][0]["tender_id"] == "arce-current-calls:product-1"
    assert payload["items"][0]["severity"] in {"alta", "media"}
    assert payload["items"][0]["coverage_status"] in {"parcial", "suficiente"}
    assert "garantia" in payload["items"][0]["traceability"]["reason_codes"]


def test_product_risk_radar_endpoint_detects_short_deadline_signal() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    with session_manager.session() as session:
        tender = session.scalar(select(Tender).where(Tender.external_id == "arce-current-calls:product-1"))
        assert tender is not None
        tender.closing_at = datetime(2026, 4, 15, 12, 0, tzinfo=UTC)
        pending_doc = session.scalar(select(Document).where(Document.file_name == "anexo_1.pdf"))
        assert pending_doc is not None
        pending_doc.text_extraction_status = "completed"
        session.commit()
    client = build_client(session_manager)

    response = client.get("/api/v1/product/risk-radar?tender_id=arce-current-calls:product-1")

    assert response.status_code == 200
    payload = response.json()
    assert "plazo_corto" in payload["items"][0]["traceability"]["reason_codes"]
    assert payload["items"][0]["primary_risk_type"] == "plazo_corto"


def test_product_risk_radar_endpoint_returns_incomplete_coverage_when_tender_has_no_document_signal() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/product/risk-radar?tender_id=arce-current-calls:product-2")

    assert response.status_code == 200
    payload = response.json()
    assert payload["items"][0]["coverage_status"] == "incompleta"
    assert "evidencia_incompleta" in payload["items"][0]["traceability"]["reason_codes"]


def test_product_competitor_concentration_endpoint_returns_live_descriptive_reading() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/product/competitor-concentration?tender_id=arce-current-calls:product-1&window_months=24")

    assert response.status_code == 200
    payload = response.json()
    assert payload["concentration_summary"]["total_awards_analyzed"] >= 5
    assert payload["concentration_summary"]["concentration_level"] in {"alta", "media", "insuficiente"}
    assert len(payload["competitor_ranking"]) >= 3
    assert "colusion" not in str(payload).lower()


def test_product_competitor_concentration_endpoint_returns_insufficient_when_no_comparable_history_exists() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/product/competitor-concentration?tender_id=arce-current-calls:product-2")

    assert response.status_code == 200
    payload = response.json()
    assert payload["concentration_summary"]["concentration_level"] == "insuficiente"
    assert payload["concentration_summary"]["total_awards_analyzed"] == 0
    assert payload["competitor_ranking"] == []


def test_pricing_intelligence_isolated_route_serves_demo_shell() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/pricing-intelligence-v1/?mode=demo")

    assert response.status_code == 200
    assert "pricing_intelligence_lab_v1" in response.text


def test_risk_radar_isolated_route_serves_demo_shell() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/risk-radar-v2/?mode=demo")

    assert response.status_code == 200
    assert "risk-radar-v2" in response.text
    assert "riesgo operativo por tender" in response.text


def test_competitor_concentration_isolated_route_serves_demo_shell() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/competitor-concentration-v1/?mode=demo")

    assert response.status_code == 200
    assert "competitor_concentration_lab_v1" in response.text


def test_import_cost_estimator_isolated_route_serves_demo_shell() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/import-cost-estimator-v1/?mode=demo")

    assert response.status_code == 200
    assert "import_cost_estimator_v1" in response.text


def test_product_supplier_profile_returns_404_for_unknown_supplier() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/product/suppliers/999999999999/profile")

    assert response.status_code == 404


def test_product_taxonomy_tree_returns_procurement_types_and_org_hierarchy_with_stable_shape() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    procurement_response = client.get("/api/v1/product/taxonomies/procurement_type/tree")
    org_response = client.get("/api/v1/product/taxonomies/org_hierarchy/tree")

    assert procurement_response.status_code == 200
    assert org_response.status_code == 200

    procurement_payload = procurement_response.json()
    org_payload = org_response.json()

    assert procurement_payload == {
        "nodes": [
            {
                "id": "procurement_type:cd",
                "code": "CD",
                "label": "CD",
                "parent_id": None,
                "children_count": 0,
            },
            {
                "id": "procurement_type:lp",
                "code": "LP",
                "label": "LP",
                "parent_id": None,
                "children_count": 0,
            },
        ]
    }
    assert org_payload == {
        "nodes": [
            {
                "id": "org_hierarchy:asse",
                "code": "ASSE",
                "label": "ASSE",
                "parent_id": None,
                "children_count": 0,
            }
        ]
    }


def test_product_taxonomy_tree_degrades_sice_honestly_and_rejects_unknown_type() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    sice_response = client.get("/api/v1/product/taxonomies/sice/tree")
    unknown_response = client.get("/api/v1/product/taxonomies/unknown/tree")

    assert sice_response.status_code == 200
    assert sice_response.json() == {"nodes": []}
    assert unknown_response.status_code == 404


def test_product_alert_profiles_can_be_created_listed_previewed_and_deleted_per_workspace() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    create_response = client.post(
        "/api/v1/product/alerts/profiles",
        json={
            "name": "LP activas ASSE",
            "filter_config": {
                "org_id": "ASSE",
                "procurement_type": "LP",
                "status": "active",
            },
            "notify_on_new": True,
            "frequency": "daily",
            "channels": ["inbox"],
            "active": True,
        },
    )

    assert create_response.status_code == 201
    created = create_response.json()
    assert created["name"] == "LP activas ASSE"
    assert created["match_count"] == 1
    assert created["filter_config"]["org_id"] == "ASSE"

    list_response = client.get("/api/v1/product/alerts/profiles")
    assert list_response.status_code == 200
    listed = list_response.json()["items"]
    assert len(listed) == 1
    assert listed[0]["id"] == created["id"]

    preview_response = client.post(
        "/api/v1/product/alerts/preview",
        json={"filter_config": {"org_id": "ASSE", "procurement_type": "LP", "status": "active"}},
    )
    assert preview_response.status_code == 200
    assert preview_response.json() == {"match_count": 1}

    delete_response = client.delete(f"/api/v1/product/alerts/profiles/{created['id']}")
    assert delete_response.status_code == 204
    assert client.get("/api/v1/product/alerts/profiles").json() == {"items": []}


def test_product_watches_can_be_created_listed_and_deleted_per_workspace() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    create_response = client.post(
        "/api/v1/product/watches",
        json={"tender_id": "arce-current-calls:product-1", "active": True},
    )
    assert create_response.status_code == 201
    created = create_response.json()
    assert created["tender_id"] == "arce-current-calls:product-1"
    assert created["tender_title"] == "Compra de insumos medicos"

    list_response = client.get("/api/v1/product/watches")
    assert list_response.status_code == 200
    assert list_response.json()["items"][0]["id"] == created["id"]

    delete_response = client.delete(f"/api/v1/product/watches/{created['id']}")
    assert delete_response.status_code == 204
    assert client.get("/api/v1/product/watches").json() == {"items": []}
