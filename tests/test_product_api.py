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
from app.services.identity_backfill import IdentityBackfillService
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
    IdentifierSchemeCatalog,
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
    seed_identity_projection(session_manager)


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
    assert payload["supplier_snapshot"]["awards_count"] == 2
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


def seed_identity_projection(session_manager: StubSessionManager) -> None:
    with session_manager.session() as session:
        if session.get(IdentifierSchemeCatalog, "rut_uy") is None:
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
    IdentityBackfillService(session_manager).backfill_from_suppliers(apply=True)


def seed_award_benchmark_history(session_manager: StubSessionManager) -> None:
    with session_manager.session() as session:
        supplier = session.scalar(select(Supplier).where(Supplier.tax_id == "216684990015"))
        assert supplier is not None
        session.add_all(
            [
                SupplierAwardHistory(
                    supplier_id=supplier.id,
                    supplier_tax_id=supplier.tax_id,
                    supplier_name=supplier.name,
                    supplier_normalized_name=supplier.normalized_name,
                    buyer_name="ASSE",
                    buyer_normalized_name="ASSE",
                    ocid="ocds-uy-002",
                    award_id="award-2",
                    award_title="Compra hospitalaria 2",
                    award_status="active",
                    award_date=datetime(2025, 12, 10, 12, 0, tzinfo=UTC),
                    amount=162000,
                    amount_currency="UYU",
                    amount_uyu=162000,
                    source_url="https://example.test/awards/2",
                ),
                SupplierAwardHistory(
                    supplier_id=supplier.id,
                    supplier_tax_id=supplier.tax_id,
                    supplier_name=supplier.name,
                    supplier_normalized_name=supplier.normalized_name,
                    buyer_name="ASSE",
                    buyer_normalized_name="ASSE",
                    ocid="ocds-uy-003",
                    award_id="award-3",
                    award_title="Compra hospitalaria 3",
                    award_status="active",
                    award_date=datetime(2025, 10, 5, 12, 0, tzinfo=UTC),
                    amount=171000,
                    amount_currency="UYU",
                    amount_uyu=171000,
                    source_url="https://example.test/awards/3",
                ),
                SupplierAwardHistory(
                    supplier_id=supplier.id,
                    supplier_tax_id=supplier.tax_id,
                    supplier_name=supplier.name,
                    supplier_normalized_name=supplier.normalized_name,
                    buyer_name="ASSE",
                    buyer_normalized_name="ASSE",
                    ocid="ocds-uy-004",
                    award_id="award-4",
                    award_title="Compra hospitalaria 4",
                    award_status="active",
                    award_date=datetime(2025, 8, 20, 12, 0, tzinfo=UTC),
                    amount=168500,
                    amount_currency="UYU",
                    amount_uyu=168500,
                    source_url="https://example.test/awards/4",
                ),
                SupplierAwardHistory(
                    supplier_id=supplier.id,
                    supplier_tax_id=supplier.tax_id,
                    supplier_name=supplier.name,
                    supplier_normalized_name=supplier.normalized_name,
                    buyer_name="ASSE",
                    buyer_normalized_name="ASSE",
                    ocid="ocds-uy-005",
                    award_id="award-5",
                    award_title="Compra hospitalaria 5",
                    award_status="active",
                    award_date=datetime(2025, 6, 12, 12, 0, tzinfo=UTC),
                    amount=174200,
                    amount_currency="UYU",
                    amount_uyu=174200,
                    source_url="https://example.test/awards/5",
                ),
                SupplierAwardHistory(
                    supplier_id=supplier.id,
                    supplier_tax_id=supplier.tax_id,
                    supplier_name=supplier.name,
                    supplier_normalized_name=supplier.normalized_name,
                    buyer_name="MSP",
                    buyer_normalized_name="MSP",
                    ocid="ocds-uy-006",
                    award_id="award-6",
                    award_title="Compra de otra organizacion",
                    award_status="active",
                    award_date=datetime(2025, 11, 20, 12, 0, tzinfo=UTC),
                    amount=250000,
                    amount_currency="UYU",
                    amount_uyu=250000,
                    source_url="https://example.test/awards/6",
                ),
            ]
        )
        session.commit()


def seed_risk_radar_facts(session_manager: StubSessionManager) -> None:
    with session_manager.session() as session:
        document = session.scalar(select(Document).where(Document.file_name == "pliego_1.pdf"))
        extraction_run = session.scalar(select(ExtractionRun))
        assert document is not None
        assert extraction_run is not None
        session.add_all(
            [
                ExtractedFact(
                    extraction_run_id=extraction_run.id,
                    document_id=document.id,
                    fact_name="guarantee_type",
                    fact_value="Mantenimiento de oferta",
                    fact_value_text="Garantia de mantenimiento de oferta",
                    source_snippet="Garantia de mantenimiento de oferta del 5% durante toda la vigencia.",
                    page_from=4,
                    page_to=4,
                    confidence=0.91,
                    extractor_name="deterministic_rules_v1",
                ),
                ExtractedFact(
                    extraction_run_id=extraction_run.id,
                    document_id=document.id,
                    fact_name="penalty_clause",
                    fact_value="Multas por demora",
                    fact_value_text="Multas por demora",
                    source_snippet="Aplicaran multas diarias ante demoras superiores a 48 horas.",
                    page_from=11,
                    page_to=11,
                    confidence=0.89,
                    extractor_name="deterministic_rules_v1",
                ),
                ExtractedFact(
                    extraction_run_id=extraction_run.id,
                    document_id=document.id,
                    fact_name="evaluation_criterion",
                    fact_value="Menor precio",
                    fact_value_text="Menor precio",
                    source_snippet="El criterio principal de evaluacion sera el menor precio ofertado.",
                    page_from=8,
                    page_to=8,
                    confidence=0.84,
                    extractor_name="deterministic_rules_v1",
                ),
            ]
        )
        session.commit()


def seed_competitor_concentration_history(session_manager: StubSessionManager) -> None:
    with session_manager.session() as session:
        additional_suppliers = [
            Supplier(
                tax_id="219999990012",
                name="Biomedica Oriental SRL",
                normalized_name="BIOMEDICA ORIENTAL SRL",
                identity_source="rupe",
                rupe_status="active",
            ),
            Supplier(
                tax_id="218888880019",
                name="Sistemas Hospitalarios del Plata",
                normalized_name="SISTEMAS HOSPITALARIOS DEL PLATA",
                identity_source="rupe",
                rupe_status="active",
            ),
        ]
        for supplier in additional_suppliers:
            if session.scalar(select(Supplier).where(Supplier.tax_id == supplier.tax_id)) is None:
                session.add(supplier)
        session.commit()

        suppliers = {
            supplier.tax_id: supplier
            for supplier in session.scalars(
                select(Supplier).where(Supplier.tax_id.in_(["216684990015", "219999990012", "218888880019"]))
            ).all()
        }
        session.add_all(
            [
                SupplierAwardHistory(
                    supplier_id=suppliers["216684990015"].id,
                    supplier_tax_id="216684990015",
                    supplier_name=suppliers["216684990015"].name,
                    supplier_normalized_name=suppliers["216684990015"].normalized_name,
                    buyer_name="ASSE",
                    buyer_normalized_name="ASSE",
                    ocid="ocds-uy-cc-1",
                    award_id="cc-1",
                    award_title="Compra concentracion 1",
                    award_status="active",
                    award_date=datetime(2026, 3, 10, 12, 0, tzinfo=UTC),
                    amount_uyu=150000,
                    source_url="https://example.test/cc/1",
                ),
                SupplierAwardHistory(
                    supplier_id=suppliers["216684990015"].id,
                    supplier_tax_id="216684990015",
                    supplier_name=suppliers["216684990015"].name,
                    supplier_normalized_name=suppliers["216684990015"].normalized_name,
                    buyer_name="ASSE",
                    buyer_normalized_name="ASSE",
                    ocid="ocds-uy-cc-2",
                    award_id="cc-2",
                    award_title="Compra concentracion 2",
                    award_status="active",
                    award_date=datetime(2026, 2, 15, 12, 0, tzinfo=UTC),
                    amount_uyu=160000,
                    source_url="https://example.test/cc/2",
                ),
                SupplierAwardHistory(
                    supplier_id=suppliers["216684990015"].id,
                    supplier_tax_id="216684990015",
                    supplier_name=suppliers["216684990015"].name,
                    supplier_normalized_name=suppliers["216684990015"].normalized_name,
                    buyer_name="ASSE",
                    buyer_normalized_name="ASSE",
                    ocid="ocds-uy-cc-3",
                    award_id="cc-3",
                    award_title="Compra concentracion 3",
                    award_status="active",
                    award_date=datetime(2026, 1, 20, 12, 0, tzinfo=UTC),
                    amount_uyu=145000,
                    source_url="https://example.test/cc/3",
                ),
                SupplierAwardHistory(
                    supplier_id=suppliers["216684990015"].id,
                    supplier_tax_id="216684990015",
                    supplier_name=suppliers["216684990015"].name,
                    supplier_normalized_name=suppliers["216684990015"].normalized_name,
                    buyer_name="ASSE",
                    buyer_normalized_name="ASSE",
                    ocid="ocds-uy-cc-4",
                    award_id="cc-4",
                    award_title="Compra concentracion 4",
                    award_status="active",
                    award_date=datetime(2025, 12, 10, 12, 0, tzinfo=UTC),
                    amount_uyu=155000,
                    source_url="https://example.test/cc/4",
                ),
                SupplierAwardHistory(
                    supplier_id=suppliers["219999990012"].id,
                    supplier_tax_id="219999990012",
                    supplier_name=suppliers["219999990012"].name,
                    supplier_normalized_name=suppliers["219999990012"].normalized_name,
                    buyer_name="ASSE",
                    buyer_normalized_name="ASSE",
                    ocid="ocds-uy-cc-5",
                    award_id="cc-5",
                    award_title="Compra concentracion 5",
                    award_status="active",
                    award_date=datetime(2026, 2, 5, 12, 0, tzinfo=UTC),
                    amount_uyu=90000,
                    source_url="https://example.test/cc/5",
                ),
                SupplierAwardHistory(
                    supplier_id=suppliers["219999990012"].id,
                    supplier_tax_id="219999990012",
                    supplier_name=suppliers["219999990012"].name,
                    supplier_normalized_name=suppliers["219999990012"].normalized_name,
                    buyer_name="ASSE",
                    buyer_normalized_name="ASSE",
                    ocid="ocds-uy-cc-6",
                    award_id="cc-6",
                    award_title="Compra concentracion 6",
                    award_status="active",
                    award_date=datetime(2025, 11, 12, 12, 0, tzinfo=UTC),
                    amount_uyu=80000,
                    source_url="https://example.test/cc/6",
                ),
                SupplierAwardHistory(
                    supplier_id=suppliers["218888880019"].id,
                    supplier_tax_id="218888880019",
                    supplier_name=suppliers["218888880019"].name,
                    supplier_normalized_name=suppliers["218888880019"].normalized_name,
                    buyer_name="ASSE",
                    buyer_normalized_name="ASSE",
                    ocid="ocds-uy-cc-7",
                    award_id="cc-7",
                    award_title="Compra concentracion 7",
                    award_status="active",
                    award_date=datetime(2025, 10, 1, 12, 0, tzinfo=UTC),
                    amount_uyu=70000,
                    source_url="https://example.test/cc/7",
                ),
            ]
        )
        session.commit()
    seed_identity_projection(session_manager)


def test_product_award_price_benchmark_returns_prudent_summary_for_sufficient_sample() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    seed_award_benchmark_history(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/product/award-price-benchmark?tender_id=arce-current-calls:product-1&window_months=24")

    assert response.status_code == 200
    payload = response.json()
    assert payload["meta"]["tender_id"] == "arce-current-calls:product-1"
    assert payload["meta"]["organization_scope"] == "ASSE"
    assert payload["benchmark_summary"]["sample_size"] == 5
    assert payload["benchmark_summary"]["confidence"] == "strong"
    assert payload["coverage"]["comparability"] == "organization_scoped"
    assert payload["coverage"]["organization_filter_applied"] is True
    assert payload["coverage"]["sample_size"] == 5
    assert len(payload["historical_series"]) == 5
    assert payload["historical_series"][0]["organization"] == "ASSE"
    assert payload["warnings"] == []


def test_product_award_price_benchmark_degrades_honestly_for_thin_sample() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get(
        "/api/v1/product/award-price-benchmark?tender_id=arce-current-calls:product-1&supplier_tax_id=216684990015&window_months=24"
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["benchmark_summary"]["sample_size"] == 1
    assert payload["benchmark_summary"]["confidence"] == "insufficient"
    assert payload["coverage"]["supplier_filter_applied"] is True
    assert payload["warnings"]
    assert any("muestra historica es chica" in item.lower() for item in payload["warnings"])


def test_product_award_price_benchmark_returns_no_data_without_claiming_signal() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/product/award-price-benchmark?organization_name=ANEP&window_months=24")

    assert response.status_code == 200
    payload = response.json()
    assert payload["benchmark_summary"]["sample_size"] == 0
    assert payload["benchmark_summary"]["confidence"] == "insufficient"
    assert payload["historical_series"] == []
    assert payload["warnings"] == ["No hay adjudicaciones observadas que cumplan el criterio actual."]


def test_product_risk_radar_returns_signals_with_traceable_evidence() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    seed_risk_radar_facts(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/product/risk-radar?tender_id=arce-current-calls:product-1")

    assert response.status_code == 200
    payload = response.json()
    assert payload["meta"]["tender_id"] == "arce-current-calls:product-1"
    assert payload["risk_summary"]["level"] in {"high", "medium"}
    assert payload["risk_signals"]
    assert any(item["signal_type"] == "plazo_corto" for item in payload["risk_signals"])
    assert any(item["signal_type"] == "garantia" for item in payload["risk_signals"])
    assert any(item["signal_type"] == "multa_penalidad" for item in payload["risk_signals"])
    assert payload["evidence"]
    assert any(item["document_id"] for item in payload["evidence"] if item["signal_type"] != "plazo_corto")


def test_product_risk_radar_marks_partial_coverage_when_documents_are_not_fully_parsed() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/product/risk-radar?tender_id=arce-current-calls:product-1")

    assert response.status_code == 200
    payload = response.json()
    assert payload["coverage"]["status"] == "partial"
    assert payload["warnings"]
    assert any("cobertura documental es parcial" in item.lower() for item in payload["warnings"])


def test_product_risk_radar_degrades_to_insufficient_when_no_documents_exist() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/product/risk-radar?tender_id=arce-current-calls:product-2")

    assert response.status_code == 200
    payload = response.json()
    assert payload["risk_summary"]["level"] == "insufficient"
    assert payload["coverage"]["status"] == "insufficient"
    assert any(item["evidence_kind"] == "tender_dates" for item in payload["evidence"])
    assert any("no hay documentos visibles" in item.lower() for item in payload["warnings"])


def test_product_competitor_concentration_returns_observable_concentration_for_sufficient_sample() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    seed_competitor_concentration_history(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/product/competitor-concentration?tender_id=arce-current-calls:product-1&window_months=24")

    assert response.status_code == 200
    payload = response.json()
    assert payload["concentration_summary"]["total_awards_considered"] == 8
    assert payload["concentration_summary"]["supplier_count"] == 3
    assert payload["concentration_summary"]["level"] in {"high", "medium"}
    assert payload["coverage"]["status"] == "sufficient"
    assert payload["top_suppliers"][0]["supplier_name"] == "ACME Salud SA"
    assert payload["top_suppliers"][0]["supplier_view_id"]
    assert payload["top_suppliers"][0]["entity_id"]


def test_product_competitor_concentration_degrades_honestly_for_thin_sample() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/product/competitor-concentration?organization_name=ASSE&window_months=24")

    assert response.status_code == 200
    payload = response.json()
    assert payload["concentration_summary"]["total_awards_considered"] == 1
    assert payload["concentration_summary"]["level"] == "insufficient"
    assert payload["coverage"]["status"] == "insufficient"
    assert payload["warnings"]


def test_product_competitor_concentration_returns_empty_when_no_awards_match() -> None:
    session_manager = build_session_manager()
    seed_product_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/product/competitor-concentration?organization_name=ANEP&window_months=24")

    assert response.status_code == 200
    payload = response.json()
    assert payload["concentration_summary"]["total_awards_considered"] == 0
    assert payload["concentration_summary"]["level"] == "insufficient"
    assert payload["top_suppliers"] == []
    assert payload["warnings"] == ["No hay adjudicaciones observadas para el criterio actual."]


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
    assert payload["awards_count"] == 2
    assert payload["top_orgs"] == [{"org_name": "ASSE", "count": 2}]
    assert payload["top_rubros"] == []
    assert {item["tender_id"] for item in payload["recent_awards"]} == {
        "arce-current-calls:product-1",
        "ocds-uy-001",
    }
    assert payload["historical_amount_uyu"] == 150000.0
    assert payload["evidence_summary"]["coverage"] in {"high", "medium"}
    assert any("rubros" in note.lower() for note in payload["evidence_summary"]["notes"])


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
