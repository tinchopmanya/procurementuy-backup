from __future__ import annotations

from contextlib import contextmanager
from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.dependencies import fact as fact_dependencies
from app.main import create_app
from app.services.fact import FactQueryService
from procurement_db.base import Base
from procurement_db.models import Document, DocumentPageText, ExtractedFact, ExtractionRun, Tender
from worker.structured_facts import STRUCTURED_FACT_EXTRACTOR_NAME, ExtractStructuredFactsService, extract_structured_facts


PAGE_1 = """
Organismo: Intendencia de Montevideo
Licitacion Publica Numero 123/2026
Fecha y hora de apertura: 10/04/2026 11:30
Fecha limite: 09/04/2026 17:00
Criterio de adjudicacion: menor precio
""".strip()

PAGE_2 = """
Este procedimiento corresponde a Licitacion Publica.
Otra informacion administrativa.
""".strip()

PAGE_3 = """
Garantia de mantenimiento de oferta: 1%
Garantia de cumplimiento de contrato: 5%
Multa diaria: 0.5%
Plazo de entrega: 30 dias corridos
Vigencia del contrato: 12 meses
Fecha limite de consultas: 08/04/2026 15:00
Criterio tecnico: 40 puntos
Criterio antecedentes: 20 puntos
Criterio plazo: 10 puntos
""".strip()

PAGE_4_FALSE_POSITIVES = """
Se valoraran antecedentes institucionales del organismo en terminos generales.
El precio mas bajo historico del mercado no constituye criterio de adjudicacion.
Las consultas recibidas hasta ahora fueron varias, pero no fijan fecha limite.
""".strip()

PAGE_5_AWARD_SUPPLIER = """
Resolucion de adjudicacion
Se adjudica a ACME SA.
Proveedor adjudicatario RUT: 216684990015.
""".strip()

PAGE_6_GENERIC_AWARD_LANGUAGE = """
La empresa adjudicataria en concepto de pagos salariales debera presentar constancias de cumplimiento.
El oferente cuya oferta haya sido adjudicada debera concurrir dentro de los 5 dias habiles.
""".strip()

PAGE_7_AWARD_TABLE = """
Resolucion de adjudicacion
Proveedor adjudicatario | RUT
ACME SA | 216684990015
""".strip()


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


def seed_document_with_page_text(session_manager: StubSessionManager) -> tuple[Tender, Document]:
    with session_manager.session() as session:
        tender = Tender(external_id="arce-current-calls:structured", title="Tender estructurado", status="active")
        document = Document(
            tender=tender,
            document_type="pliego",
            file_name="pliego.pdf",
            title="Pliego principal",
            source_url="https://example.test/pliego.pdf",
            storage_path="docs/pliego.pdf",
            sha256="1" * 64,
            mime_type="application/pdf",
            downloaded_at=datetime(2026, 4, 8, 1, 20, tzinfo=UTC),
            text_extraction_status="completed",
            text_extracted_at=datetime(2026, 4, 8, 1, 21, tzinfo=UTC),
        )
        session.add_all(
            [
                tender,
                document,
                DocumentPageText(
                    document=document,
                    page_number=1,
                    text_content=PAGE_1,
                    extraction_method="pdf_native_pypdf",
                ),
                DocumentPageText(
                    document=document,
                    page_number=2,
                    text_content=PAGE_2,
                    extraction_method="pdf_native_pypdf",
                ),
                DocumentPageText(
                    document=document,
                    page_number=3,
                    text_content=PAGE_3,
                    extraction_method="pdf_native_pypdf",
                ),
                DocumentPageText(
                    document=document,
                    page_number=4,
                    text_content=PAGE_4_FALSE_POSITIVES,
                    extraction_method="pdf_native_pypdf",
                ),
                DocumentPageText(
                    document=document,
                    page_number=5,
                    text_content=PAGE_5_AWARD_SUPPLIER,
                    extraction_method="pdf_native_pypdf",
                ),
            ]
        )
        session.commit()
        session.refresh(tender)
        session.refresh(document)
        return tender, document


def test_extract_structured_facts_detects_small_field_set() -> None:
    page_texts = [
        DocumentPageText(document_id=None, page_number=1, text_content=PAGE_1, extraction_method="pdf_native_pypdf"),
        DocumentPageText(document_id=None, page_number=2, text_content=PAGE_2, extraction_method="pdf_native_pypdf"),
        DocumentPageText(document_id=None, page_number=3, text_content=PAGE_3, extraction_method="pdf_native_pypdf"),
        DocumentPageText(document_id=None, page_number=4, text_content=PAGE_4_FALSE_POSITIVES, extraction_method="pdf_native_pypdf"),
        DocumentPageText(document_id=None, page_number=5, text_content=PAGE_5_AWARD_SUPPLIER, extraction_method="pdf_native_pypdf"),
    ]

    facts = extract_structured_facts(page_texts)
    fact_map = {fact.fact_name: fact for fact in facts}

    assert fact_map["nro_licitacion"].fact_value == "123/2026"
    assert fact_map["organismo"].fact_value == "Intendencia de Montevideo"
    assert fact_map["opening_at"].fact_value == "2026-04-10T11:30:00+00:00"
    assert fact_map["closing_at"].fact_value == "2026-04-09T17:00:00+00:00"
    assert fact_map["procurement_method"].fact_value == "licitacion publica"
    assert fact_map["criterio_precio"].fact_value == "menor precio"
    assert fact_map["criterio_precio"].page_from == 1
    assert "menor precio" in fact_map["criterio_precio"].source_snippet.lower()
    assert fact_map["garantia_mantenimiento_oferta"].fact_value == "1%"
    assert fact_map["garantia_mantenimiento_oferta"].fact_value_num == 1.0
    assert fact_map["garantia_mantenimiento_oferta"].unit == "pct"
    assert fact_map["garantia_cumplimiento"].fact_value == "5%"
    assert fact_map["garantia_cumplimiento"].fact_value_num == 5.0
    assert fact_map["garantia_cumplimiento"].unit == "pct"
    assert fact_map["multa_diaria_pct"].fact_value == "0.5%"
    assert fact_map["multa_diaria_pct"].fact_value_num == 0.5
    assert fact_map["multa_diaria_pct"].unit == "pct"
    assert fact_map["plazo_entrega"].fact_value == "30 dias corridos"
    assert fact_map["plazo_entrega"].fact_value_num == 30.0
    assert fact_map["plazo_entrega"].unit == "dias_corridos"
    assert fact_map["vigencia_contrato"].fact_value == "12 meses"
    assert fact_map["vigencia_contrato"].fact_value_num == 12.0
    assert fact_map["vigencia_contrato"].unit == "meses"
    assert fact_map["fecha_limite_consultas"].fact_value == "2026-04-08T15:00:00+00:00"
    assert fact_map["criterio_tecnico"].fact_value == "40 puntos"
    assert fact_map["criterio_tecnico"].fact_value_num == 40.0
    assert fact_map["criterio_tecnico"].unit == "puntos"
    assert fact_map["criterio_antecedentes"].fact_value == "20 puntos"
    assert fact_map["criterio_antecedentes"].fact_value_num == 20.0
    assert fact_map["criterio_antecedentes"].unit == "puntos"
    assert fact_map["criterio_plazo"].fact_value == "10 puntos"
    assert fact_map["criterio_plazo"].fact_value_num == 10.0
    assert fact_map["criterio_plazo"].unit == "puntos"
    assert fact_map["award_supplier_tax_id"].fact_value == "216684990015"
    assert "ACME SA" in fact_map["award_supplier_name"].fact_value
    assert fact_map["award_supplier_name"].fact_value == "ACME SA"
    assert fact_map["award_supplier_name"].confidence >= 0.98
    assert fact_map["award_supplier_tax_id"].confidence >= 0.96
    assert fact_map["garantia_mantenimiento_oferta"].page_from == 3
    assert "garantia de mantenimiento de oferta" in fact_map["garantia_mantenimiento_oferta"].source_snippet.lower()


def test_extract_structured_facts_reduces_false_positives_without_labels() -> None:
    page_texts = [
        DocumentPageText(document_id=None, page_number=4, text_content=PAGE_4_FALSE_POSITIVES, extraction_method="pdf_native_pypdf"),
    ]

    facts = extract_structured_facts(page_texts)
    fact_names = {fact.fact_name for fact in facts}

    assert "criterio_antecedentes" not in fact_names
    assert "criterio_precio" not in fact_names
    assert "fecha_limite_consultas" not in fact_names


def test_extract_structured_facts_rejects_generic_award_supplier_language() -> None:
    page_texts = [
        DocumentPageText(document_id=None, page_number=6, text_content=PAGE_6_GENERIC_AWARD_LANGUAGE, extraction_method="pdf_native_pypdf"),
    ]

    facts = extract_structured_facts(page_texts)
    fact_names = {fact.fact_name for fact in facts}

    assert "award_supplier_name" not in fact_names
    assert "supplier_name" not in fact_names


def test_extract_structured_facts_detects_award_pair_from_table_line() -> None:
    page_texts = [
        DocumentPageText(document_id=None, page_number=7, text_content=PAGE_7_AWARD_TABLE, extraction_method="pdf_native_pypdf"),
    ]

    facts = extract_structured_facts(page_texts)
    fact_map = {fact.fact_name: fact for fact in facts}

    assert fact_map["award_supplier_tax_id"].fact_value == "216684990015"
    assert fact_map["award_supplier_tax_id"].confidence >= 0.995
    assert fact_map["award_supplier_name"].fact_value == "ACME SA"
    assert fact_map["award_supplier_name"].confidence >= 0.995
    assert "ACME SA" in fact_map["award_supplier_tax_id"].source_snippet


def test_extract_structured_facts_service_persists_facts_with_evidence() -> None:
    session_manager = build_session_manager()
    _, document = seed_document_with_page_text(session_manager)
    service = ExtractStructuredFactsService(session_manager)

    result = service.run(limit=10)

    assert result.documents_seen == 1
    assert result.facts_written == 18

    with session_manager.session() as session:
        facts = session.scalars(
            select(ExtractedFact).where(ExtractedFact.document_id == document.id).order_by(ExtractedFact.fact_name.asc())
        ).all()
        run = session.scalar(select(ExtractionRun).where(ExtractionRun.extractor_name == STRUCTURED_FACT_EXTRACTOR_NAME))

    assert len(facts) == 18
    assert facts[0].extractor_name == STRUCTURED_FACT_EXTRACTOR_NAME
    assert facts[0].source_snippet
    assert facts[0].page_from >= 1
    assert facts[0].page_to >= facts[0].page_from
    assert any(fact.fact_name == "multa_diaria_pct" and fact.fact_value_num == 0.5 and fact.unit == "pct" for fact in facts)
    assert any(fact.fact_name == "plazo_entrega" and fact.fact_value_num == 30.0 and fact.unit == "dias_corridos" for fact in facts)
    assert any(fact.fact_name == "award_supplier_tax_id" and fact.fact_value == "216684990015" for fact in facts)
    assert any(fact.fact_name == "award_supplier_name" and "ACME SA" in fact.fact_value for fact in facts)
    assert run is not None
    assert run.status == "completed"
    assert run.facts_written == 18


def test_extract_structured_facts_service_includes_completed_partial_documents() -> None:
    session_manager = build_session_manager()
    _, document = seed_document_with_page_text(session_manager)
    with session_manager.session() as session:
        current = session.get(Document, document.id)
        current.text_extraction_status = "completed_partial"
        session.commit()

    service = ExtractStructuredFactsService(session_manager)
    result = service.run(limit=10)

    assert result.documents_seen == 1
    assert result.facts_written >= 18


def test_extract_structured_facts_service_prioritizes_metadata_rich_documents_before_newer_baseline() -> None:
    session_manager = build_session_manager()
    with session_manager.session() as session:
        tender = Tender(external_id="arce-current-calls:structured-priority", title="Tender prioridad facts", status="active")
        baseline = Document(
            tender=tender,
            document_type="pliego",
            file_name="pliego_generico.pdf",
            title="Pliego generico",
            source_url="https://example.test/pliego_generico.pdf",
            storage_path="docs/pliego_generico.pdf",
            sha256="9" * 64,
            mime_type="application/pdf",
            downloaded_at=datetime(2026, 4, 8, 2, 30, tzinfo=UTC),
            text_extraction_status="completed",
            text_extracted_at=datetime(2026, 4, 8, 2, 31, tzinfo=UTC),
        )
        targeted = Document(
            tender=tender,
            document_type="anexo",
            file_name="adjunto_1.pdf",
            title="Adjunto generico",
            metadata_json={
                "source_title": "Resolucion de adjudicacion ACME",
                "source_label": "Resolucion de adjudicacion ACME",
                "source_link_context": "xml:aclaraciones_adj/aclaracion/@texto",
            },
            source_url="https://example.test/adjunto_1.pdf",
            storage_path="docs/adjunto_1.pdf",
            sha256="a" * 64,
            mime_type="application/pdf",
            downloaded_at=datetime(2026, 4, 8, 1, 30, tzinfo=UTC),
            text_extraction_status="completed",
            text_extracted_at=datetime(2026, 4, 8, 1, 31, tzinfo=UTC),
        )
        admin_like = Document(
            tender=tender,
            document_type="aclaracion_llamado",
            file_name="resolucion_prorroga.pdf",
            title="Resolucion de prorroga",
            metadata_json={
                "source_title": "Resolucion de prorroga",
                "source_label": "Resolucion de prorroga",
                "source_link_context": "xml:aclaraciones_adj/aclaracion/@texto",
            },
            source_url="https://example.test/resolucion_prorroga.pdf",
            storage_path="docs/resolucion_prorroga.pdf",
            sha256="b" * 64,
            mime_type="application/pdf",
            downloaded_at=datetime(2026, 4, 8, 3, 30, tzinfo=UTC),
            text_extraction_status="completed",
            text_extracted_at=datetime(2026, 4, 8, 3, 31, tzinfo=UTC),
        )
        session.add_all(
            [
                tender,
                baseline,
                targeted,
                admin_like,
                DocumentPageText(
                    document=baseline,
                    page_number=1,
                    text_content=PAGE_1,
                    extraction_method="pdf_native_pypdf",
                ),
                DocumentPageText(
                    document=targeted,
                    page_number=1,
                    text_content=PAGE_7_AWARD_TABLE,
                    extraction_method="pdf_native_pypdf",
                ),
                DocumentPageText(
                    document=admin_like,
                    page_number=1,
                    text_content="Resolucion de prorroga del llamado.",
                    extraction_method="pdf_native_pypdf",
                ),
            ]
        )
        session.commit()
        session.refresh(baseline)
        session.refresh(targeted)
        session.refresh(admin_like)

    service = ExtractStructuredFactsService(session_manager)
    result = service.run(limit=1)

    assert result.documents_seen == 1
    assert result.facts_written == 2

    with session_manager.session() as session:
        baseline_facts = session.scalars(select(ExtractedFact).where(ExtractedFact.document_id == baseline.id)).all()
        admin_like_facts = session.scalars(select(ExtractedFact).where(ExtractedFact.document_id == admin_like.id)).all()
        targeted_facts = session.scalars(
            select(ExtractedFact).where(ExtractedFact.document_id == targeted.id).order_by(ExtractedFact.fact_name.asc())
        ).all()

    assert baseline_facts == []
    assert admin_like_facts == []
    assert [fact.fact_name for fact in targeted_facts] == ["award_supplier_name", "award_supplier_tax_id"]


def test_document_and_tender_facts_endpoints_return_evidence() -> None:
    session_manager = build_session_manager()
    tender, document = seed_document_with_page_text(session_manager)

    with session_manager.session() as session:
        extraction_run = ExtractionRun(
            extractor_name=STRUCTURED_FACT_EXTRACTOR_NAME,
            status="completed",
            started_at=datetime(2026, 4, 8, 1, 30, tzinfo=UTC),
            finished_at=datetime(2026, 4, 8, 1, 31, tzinfo=UTC),
            documents_seen=1,
            facts_written=2,
        )
        session.add(extraction_run)
        session.flush()
        session.add_all(
            [
                ExtractedFact(
                    extraction_run_id=extraction_run.id,
                    document_id=document.id,
                    fact_name="organismo",
                    fact_value="Intendencia de Montevideo",
                    source_snippet="Organismo: Intendencia de Montevideo",
                    page_from=1,
                    page_to=1,
                    confidence=0.98,
                    extractor_name=STRUCTURED_FACT_EXTRACTOR_NAME,
                ),
                ExtractedFact(
                    extraction_run_id=extraction_run.id,
                    document_id=document.id,
                    fact_name="nro_licitacion",
                    fact_value="123/2026",
                    source_snippet="Licitacion Publica Numero 123/2026",
                    page_from=1,
                    page_to=1,
                    confidence=0.98,
                    extractor_name=STRUCTURED_FACT_EXTRACTOR_NAME,
                ),
            ]
        )
        session.commit()

    app = create_app()
    app.dependency_overrides[fact_dependencies.get_fact_query_service] = lambda: FactQueryService(session_manager)
    client = TestClient(app)

    document_response = client.get(f"/api/v1/documents/{document.id}/facts")
    tender_response = client.get(f"/api/v1/tenders/{tender.external_id}/facts")

    assert document_response.status_code == 200
    assert tender_response.status_code == 200
    document_payload = document_response.json()
    tender_payload = tender_response.json()
    assert len(document_payload["items"]) == 2
    assert document_payload["items"][0]["source_snippet"]
    assert "fact_value_text" in document_payload["items"][0]
    assert len(tender_payload["items"]) == 2
    assert tender_payload["items"][0]["document_id"] == str(document.id)


def test_document_facts_endpoint_returns_404_for_missing_document() -> None:
    session_manager = build_session_manager()
    app = create_app()
    app.dependency_overrides[fact_dependencies.get_fact_query_service] = lambda: FactQueryService(session_manager)
    client = TestClient(app)

    response = client.get("/api/v1/documents/00000000-0000-0000-0000-000000000000/facts")

    assert response.status_code == 404
