from __future__ import annotations

import json
import io
import zipfile
from datetime import UTC, date, datetime
from contextlib import contextmanager
from types import SimpleNamespace
import ssl
from urllib.error import URLError

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.dependencies import observable_intelligence as observable_intelligence_dependencies
from app.dependencies import supplier as supplier_dependencies
from app.dependencies import tender as tender_dependencies
from app.main import create_app
from app.services.identity import EntityResolutionService
from app.services.identity_backfill import IdentityBackfillService
from app.services.enrichment_sync import ProcurementEnrichmentSyncService
from app.services.observable_intelligence_institutional import InstitutionalObservableIntelligenceService
from app.services.supplier import SupplierQueryService
from app.services.tender import TenderQueryService
from procurement_db.base import Base
from procurement_db.models import (
    Document,
    DocumentPageText,
    Entity,
    EntityIdentifier,
    EntityMatchReview,
    ExtractedFact,
    ExtractionRun,
    FxRate,
    IdentifierSchemeCatalog,
    Supplier,
    SupplierAwardHistory,
    SupplierView,
    TcrResolution,
    Tender,
)


RUPE_PACKAGE = {
    "success": True,
    "result": {
        "resources": [
            {
                "id": "rupe-csv-resource",
                "name": "RUPE marzo 2026",
                "format": "CSV",
                "created": "2026-03-31T00:00:00.000000",
                "last_modified": "2026-03-31T00:00:00.000000",
                "url": "https://catalogodatos.gub.uy/rupe-marzo-2026.csv",
            }
        ]
    },
}

RUPE_CSV = """País;Identificación;Denominación Social;Domicilio Fiscal;Localidad;Departamento;Estado
URUGUAY;216684990015;ACME SA;Av. Uruguay 1234;Montevideo;Montevideo;ACTIVO
"""

BCU_HTML = """
<html><body>
<div>cierre del 10/04/2026</div>
<span>US$ Prom. Fdo. </span><span class="valor">40,223</span>
<span>Euro </span><span class="valor">47,1896</span>
<span>Peso Arg. Billete </span><span class="valor">0,030</span>
<span>Real Billete </span><span class="valor">8,175</span>
</body></html>
"""

TCR_SEARCH_HTML = """
<html><body>
<a href="resoluciones_busqueda.php?id=39546">Resolucion</a>
<div><span>Fecha Resolución</span> 27/07/2022</div>
<div><span>Organismo</span> Administración Central / Ministerio de Economía y Finanzas</div>
<div><span>Tema</span> Contrataciones de Bienes y Servicios / Licitaciones Públicas</div>
<p>VISTO: antecedentes vinculados a licitacion publica.</p>
</body></html>
"""

TCR_DETAIL_HTML = """
<html><body>
<h1>Resolución 39546</h1>
<div><span>Fecha Resolución</span> 27/07/2022</div>
<div><span>Organismo</span> Ministerio de Economía y Finanzas</div>
<div><span>Tema</span> Contrataciones de Bienes y Servicios / Licitaciones Públicas</div>
<div class="resolucion_texto">VISTO: llamado licitatorio.</div>
<a href="archivos/resoluciones_39546_r2022-17-1-0003392.pdf">PDF</a>
</body></html>
"""

ARCE_HISTORIC_PACKAGE = {
    "success": True,
    "result": {
        "resources": [
            {
                "id": "historic-2025",
                "name": "Compras 2025",
                "format": "json",
                "last_modified": "2026-01-19T00:00:00.000000",
                "url": "https://catalogodatos.gub.uy/ocds-2025.zip",
            }
        ]
    },
}


def build_awards_zip_bytes() -> bytes:
    payload = {
        "releases": [
            {
                "initiationType": "tender",
                "tag": ["award"],
                "date": "2025-01-15T12:00:00Z",
                "ocid": "ocds-yfs5dr-i455643",
                "id": "adjudicacion-i455643",
                "buyer": {"id": "61-1", "name": "UTE"},
                "awards": [
                    {
                        "id": "R/216684990015",
                        "title": "Servicio adjudicado",
                        "date": "2025-01-15T12:00:00Z",
                        "status": "active",
                        "documents": [{"url": "https://www.comprasestatales.gub.uy/Resoluciones/acta_i455643.pdf"}],
                        "items": [
                            {
                                "id": 1,
                                "quantity": 2.0,
                                "unit": {"value": {"amount": 40223.0, "currency": "UYU"}},
                            }
                        ],
                        "suppliers": [{"id": "R/216684990015", "name": "ACME SA"}],
                    }
                ],
            }
        ]
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("2025/a-01-2025.json", json.dumps(payload))
    return buffer.getvalue()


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


class StubEnrichmentSyncService(ProcurementEnrichmentSyncService):
    def _fetch_text(self, url: str, accept: str | None = None) -> str:
        if "package_show" in url:
            if "arce-datos-historicos-de-compras" in url:
                return json.dumps(ARCE_HISTORIC_PACKAGE)
            return json.dumps(RUPE_PACKAGE)
        if "Cotizaciones" in url:
            return BCU_HTML
        if "resultado_busqueda" in url:
            return TCR_SEARCH_HTML
        if "resoluciones_busqueda" in url:
            return TCR_DETAIL_HTML
        raise AssertionError(f"unexpected text url {url}")

    def _fetch_bytes(self, url: str) -> bytes:
        if url.endswith(".csv"):
            return RUPE_CSV.encode("utf-8")
        if url.endswith("ocds-2025.zip"):
            return build_awards_zip_bytes()
        raise AssertionError(f"unexpected bytes url {url}")

    def _fetch_text_with_transport(
        self,
        url: str,
        accept: str | None = None,
        *,
        allow_insecure_retry: bool = False,
    ) -> tuple[str, str]:
        return self._fetch_text(url, accept=accept), "verified_tls"

    def _fetch_rupe_bytes(self, url: str, *, referer: str) -> bytes:
        return self._fetch_bytes(url)

    def _lookup_dgi_certificate(self, tax_id: str) -> dict:
        return {
            "status": "valid",
            "issue_date": date(2026, 4, 1),
            "expiry_date": date(2026, 5, 1),
            "denomination": "ACME SA",
            "fiscal_address": "Av. Uruguay 1234",
            "query_mode": "stubbed_live",
            "source_url": "https://serviciosdp.dgi.gub.uy/example",
            "response_payload": "<ok />",
            "error_detail": None,
        }


def build_session_manager() -> StubSessionManager:
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    return StubSessionManager(session_factory)


def seed_tender_enrichment_fixture(session_manager: StubSessionManager) -> Tender:
    with session_manager.session() as session:
        supplier = Supplier(
            tax_id="216684990015",
            name="ACME SA",
            normalized_name="ACME SA",
            rupe_status="ACTIVO",
            dgi_cert_status="valid",
            dgi_checked_at=datetime(2026, 4, 10, 12, 0, tzinfo=UTC),
        )
        tender = Tender(
            external_id="arce-current-calls:enrichment",
            title="Compra con enrichment",
            status="active",
            published_at=datetime(2026, 4, 10, 9, 0, tzinfo=UTC),
            procurement_method="licitacion publica",
        )
        document = Document(
            tender=tender,
            document_type="pliego",
            file_name="pliego.pdf",
            title="Pliego",
            source_url="https://example.test/pliego.pdf",
            storage_path="docs/pliego.pdf",
            sha256="1" * 64,
            mime_type="application/pdf",
            downloaded_at=datetime(2026, 4, 10, 9, 30, tzinfo=UTC),
        )
        extraction_run = ExtractionRun(
            extractor_name="deterministic_rules_v1",
            status="completed",
            started_at=datetime(2026, 4, 10, 9, 45, tzinfo=UTC),
            finished_at=datetime(2026, 4, 10, 9, 46, tzinfo=UTC),
            documents_seen=1,
            facts_written=4,
        )
        session.add_all(
            [
                supplier,
                tender,
                document,
                extraction_run,
                FxRate(
                    rate_date=date(2026, 4, 10),
                    currency_code="USD",
                    rate_to_uyu=40.223,
                    rate_kind="closing",
                    source_name="BCU",
                    source_url="https://www.bcu.gub.uy/",
                    metadata_json={},
                ),
                TcrResolution(
                    external_id="39546",
                    resolution_date=date(2022, 7, 27),
                    title="Resolución 39546",
                    organization_name="Ministerio de Economía y Finanzas",
                    organization_normalized="MINISTERIO DE ECONOMÍA Y FINANZAS",
                    topic="Contrataciones",
                    summary="VISTO: llamado licitatorio.",
                    source_url="https://www.tcr.gub.uy/resoluciones_busqueda.php?id=39546",
                    pdf_url="https://www.tcr.gub.uy/archivos/resoluciones_39546_r2022-17-1-0003392.pdf",
                    metadata_json={},
                ),
                SupplierAwardHistory(
                    supplier_tax_id="216684990015",
                    supplier_name="ACME SA",
                    supplier_normalized_name="ACME SA",
                    buyer_name="Ministerio de EconomÃ­a y Finanzas",
                    buyer_normalized_name="MINISTERIO DE ECONOMÃA Y FINANZAS",
                    ocid="ocds-yfs5dr-history-1",
                    release_id="release-1",
                    award_id="award-1",
                    award_title="Adjudicacion historica",
                    award_status="active",
                    award_date=datetime(2025, 4, 10, 12, 0, tzinfo=UTC),
                    amount=1000.0,
                    amount_currency="USD",
                    amount_uyu=40223.0,
                    amount_uyu_rate_date=date(2026, 4, 10),
                    amount_calc_mode="items_sum",
                    source_url="https://catalogodatos.gub.uy/ocds-2025.zip",
                    award_document_url="https://example.test/award.pdf",
                    metadata_json={},
                ),
            ]
        )
        session.flush()
        session.add_all(
            [
                ExtractedFact(
                    extraction_run_id=extraction_run.id,
                    document_id=document.id,
                    fact_name="organismo",
                    fact_value="Ministerio de Economía y Finanzas",
                    fact_value_text="Ministerio de Economía y Finanzas",
                    source_snippet="Organismo: Ministerio de Economía y Finanzas",
                    page_from=1,
                    page_to=1,
                    confidence=0.95,
                    extractor_name="deterministic_rules_v1",
                ),
                ExtractedFact(
                    extraction_run_id=extraction_run.id,
                    document_id=document.id,
                    fact_name="supplier_tax_id",
                    fact_value="216684990015",
                    fact_value_text="216684990015",
                    source_snippet="RUT proveedor: 216684990015",
                    page_from=1,
                    page_to=1,
                    confidence=0.92,
                    extractor_name="deterministic_rules_v1",
                ),
                ExtractedFact(
                    extraction_run_id=extraction_run.id,
                    document_id=document.id,
                    fact_name="supplier_name",
                    fact_value="ACME SA",
                    fact_value_text="ACME SA",
                    source_snippet="Proveedor: ACME SA",
                    page_from=1,
                    page_to=1,
                    confidence=0.88,
                    extractor_name="deterministic_rules_v1",
                ),
                ExtractedFact(
                    extraction_run_id=extraction_run.id,
                    document_id=document.id,
                    fact_name="amount_reference",
                    fact_value="USD 1000",
                    fact_value_text="USD 1000",
                    fact_value_num=1000.0,
                    unit="usd",
                    source_snippet="Monto estimado: USD 1000",
                    page_from=1,
                    page_to=1,
                    confidence=0.9,
                    extractor_name="deterministic_rules_v1",
                ),
            ]
        )
        session.commit()
        session.refresh(tender)
        return tender


def seed_tender_page_text_supplier_fixture(session_manager: StubSessionManager) -> Tender:
    with session_manager.session() as session:
        supplier = Supplier(
            tax_id="216684990015",
            name="ACME SA",
            normalized_name="ACME SA",
            rupe_status="ACTIVO",
        )
        tender = Tender(
            external_id="arce-current-calls:page-text-link",
            title="Tender con supplier en texto",
            status="active",
            published_at=datetime(2026, 4, 10, 9, 0, tzinfo=UTC),
            procurement_method="licitacion publica",
        )
        document = Document(
            tender=tender,
            document_type="pliego",
            file_name="pliego_texto.pdf",
            title="Pliego con supplier",
            metadata_json={
                "source_label": "Adjunto proveedor adjudicatario",
                "source_link_context": "xml:aclaraciones_adj/aclaracion/@texto",
            },
            source_url="https://example.test/pliego_texto.pdf",
            storage_path="docs/pliego_texto.pdf",
            sha256="2" * 64,
            mime_type="application/pdf",
            downloaded_at=datetime(2026, 4, 10, 10, 0, tzinfo=UTC),
        )
        generic_document = Document(
            tender=tender,
            document_type="pliego",
            file_name="pliego_generico.pdf",
            title="Pliego principal",
            source_url="https://example.test/pliego_generico.pdf",
            storage_path="docs/pliego_generico.pdf",
            sha256="2b" * 32,
            mime_type="application/pdf",
            downloaded_at=datetime(2026, 4, 10, 11, 0, tzinfo=UTC),
            text_extraction_status="completed",
            text_extracted_at=datetime(2026, 4, 10, 11, 1, tzinfo=UTC),
        )
        circular_document = Document(
            tender=tender,
            document_type="aclaracion_llamado",
            file_name="circular_generica.pdf",
            title="Circular general",
            source_url="https://example.test/circular_generica.pdf",
            storage_path="docs/circular_generica.pdf",
            sha256="2c" * 32,
            mime_type="application/pdf",
            downloaded_at=datetime(2026, 4, 10, 11, 5, tzinfo=UTC),
            text_extraction_status="completed",
            text_extracted_at=datetime(2026, 4, 10, 11, 6, tzinfo=UTC),
        )
        session.add_all(
            [
                supplier,
                tender,
                document,
                generic_document,
                circular_document,
                DocumentPageText(
                    document=document,
                    page_number=1,
                    text_content="Proveedor adjudicatario: ACME SA RUT 216684990015. Antecedentes del proveedor y forma de pago.",
                    extraction_method="pdf_native_pypdf",
                    metadata_json={
                        "archive_entry_name": "Acta adjudicacion.xlsx",
                        "archive_entry_ext": ".xlsx",
                        "archive_entry_rank": 1,
                        "targeting_bucket": "adjudication_candidate",
                        "targeting_reasons": ["nombre/titulo sugiere adjudicacion"],
                    },
                ),
                DocumentPageText(
                    document=circular_document,
                    page_number=1,
                    text_content="El proveedor debera presentar consultas y constancias generales.",
                    extraction_method="pdf_native_pypdf",
                ),
                SupplierAwardHistory(
                    supplier_tax_id="216684990015",
                    supplier_name="ACME SA",
                    supplier_normalized_name="ACME SA",
                    buyer_name="UTE",
                    buyer_normalized_name="UTE",
                    ocid="ocds-yfs5dr-history-2",
                    release_id="release-2",
                    award_id="award-2",
                    award_title="Adjudicacion historica 2",
                    award_status="active",
                    award_date=datetime(2025, 5, 1, 12, 0, tzinfo=UTC),
                    amount=2000.0,
                    amount_currency="UYU",
                    amount_uyu=2000.0,
                    amount_uyu_rate_date=date(2025, 5, 1),
                    amount_calc_mode="award_value",
                    source_url="https://catalogodatos.gub.uy/ocds-2025.zip",
                    award_document_url="https://example.test/award2.pdf",
                    metadata_json={},
                ),
            ]
        )
        session.commit()
        session.refresh(tender)
        return tender


def seed_tender_award_tax_fact_fixture(session_manager: StubSessionManager) -> Tender:
    with session_manager.session() as session:
        supplier = Supplier(
            tax_id="216684990015",
            name="ACME SA",
            normalized_name="ACME SA",
            rupe_status="ACTIVO",
        )
        tender = Tender(
            external_id="arce-current-calls:award-tax-fact",
            title="Tender con adjudicatario identificado",
            status="active",
            published_at=datetime(2026, 4, 10, 9, 0, tzinfo=UTC),
            procurement_method="licitacion publica",
        )
        document = Document(
            tender=tender,
            document_type="resolucion_adjudicacion",
            file_name="resolucion.pdf",
            title="Resolucion de adjudicacion",
            source_url="https://example.test/resolucion.pdf",
            storage_path="docs/resolucion.pdf",
            sha256="5" * 64,
            mime_type="application/pdf",
            downloaded_at=datetime(2026, 4, 10, 10, 0, tzinfo=UTC),
        )
        extraction_run = ExtractionRun(
            extractor_name="deterministic_rules_v1",
            status="completed",
            started_at=datetime(2026, 4, 10, 10, 5, tzinfo=UTC),
            finished_at=datetime(2026, 4, 10, 10, 6, tzinfo=UTC),
            documents_seen=1,
            facts_written=2,
        )
        session.add_all([supplier, tender, document, extraction_run])
        session.flush()
        session.add_all(
            [
                DocumentPageText(
                    document=document,
                    page_number=1,
                    text_content="Resolucion de adjudicacion\nProveedor adjudicatario | RUT\nACME SA | 216684990015",
                    extraction_method="pdf_native_pypdf",
                ),
                ExtractedFact(
                    extraction_run_id=extraction_run.id,
                    document_id=document.id,
                    fact_name="award_supplier_tax_id",
                    fact_value="216684990015",
                    fact_value_text="216684990015",
                    source_snippet="Resolucion de adjudicacion Proveedor adjudicatario | RUT ACME SA | 216684990015",
                    page_from=1,
                    page_to=1,
                    confidence=0.995,
                    extractor_name="deterministic_rules_v1",
                ),
                ExtractedFact(
                    extraction_run_id=extraction_run.id,
                    document_id=document.id,
                    fact_name="award_supplier_name",
                    fact_value="ACME SA",
                    fact_value_text="ACME SA",
                    source_snippet="Resolucion de adjudicacion Proveedor adjudicatario | RUT ACME SA | 216684990015",
                    page_from=1,
                    page_to=1,
                    confidence=0.995,
                    extractor_name="deterministic_rules_v1",
                ),
                SupplierAwardHistory(
                    supplier_tax_id="216684990015",
                    supplier_name="ACME SA",
                    supplier_normalized_name="ACME SA",
                    buyer_name="UTE",
                    buyer_normalized_name="UTE",
                    ocid="ocds-yfs5dr-history-3",
                    release_id="release-3",
                    award_id="award-3",
                    award_title="Adjudicacion historica 3",
                    award_status="active",
                    award_date=datetime(2025, 6, 1, 12, 0, tzinfo=UTC),
                    amount=3000.0,
                    amount_currency="UYU",
                    amount_uyu=3000.0,
                    amount_uyu_rate_date=date(2025, 6, 1),
                    amount_calc_mode="award_value",
                    source_url="https://catalogodatos.gub.uy/ocds-2025.zip",
                    award_document_url="https://example.test/award3.pdf",
                    metadata_json={},
                ),
            ]
        )
        session.commit()
        session.refresh(tender)
        return tender


def seed_tender_page_text_buyer_only_fixture(session_manager: StubSessionManager) -> Tender:
    with session_manager.session() as session:
        tender = Tender(
            external_id="arce-current-calls:buyer-only-text",
            title="Tender con RUT del organismo",
            status="active",
            published_at=datetime(2026, 4, 10, 9, 0, tzinfo=UTC),
        )
        document = Document(
            tender=tender,
            document_type="pliego",
            file_name="pliego_buyer.pdf",
            title="Pliego buyer",
            source_url="https://example.test/pliego_buyer.pdf",
            storage_path="docs/pliego_buyer.pdf",
            sha256="3" * 64,
            mime_type="application/pdf",
            downloaded_at=datetime(2026, 4, 10, 10, 0, tzinfo=UTC),
        )
        session.add_all(
            [
                tender,
                document,
                DocumentPageText(
                    document=document,
                    page_number=1,
                    text_content="Las facturas deberan contener la siguiente informacion: Razon Social: BANCO DE PREVISION SOCIAL. RUT: 213054160019. Atencion a proveedores.",
                    extraction_method="pdf_native_pypdf",
                ),
            ]
        )
        session.commit()
        session.refresh(tender)
        return tender


def seed_tender_generic_award_name_fact_fixture(session_manager: StubSessionManager) -> Tender:
    with session_manager.session() as session:
        tender = Tender(
            external_id="arce-current-calls:generic-award-name-fact",
            title="Tender con award supplier generico",
            status="active",
            published_at=datetime(2026, 4, 10, 9, 0, tzinfo=UTC),
        )
        document = Document(
            tender=tender,
            document_type="pliego",
            file_name="pliego_generico.pdf",
            title="Pliego generico",
            source_url="https://example.test/pliego_generico.pdf",
            storage_path="docs/pliego_generico.pdf",
            sha256="4" * 64,
            mime_type="application/pdf",
            downloaded_at=datetime(2026, 4, 10, 10, 0, tzinfo=UTC),
        )
        extraction_run = ExtractionRun(
            extractor_name="deterministic_rules_v1",
            status="completed",
            started_at=datetime(2026, 4, 10, 10, 5, tzinfo=UTC),
            finished_at=datetime(2026, 4, 10, 10, 6, tzinfo=UTC),
            documents_seen=1,
            facts_written=1,
        )
        session.add_all(
            [
                tender,
                document,
                extraction_run,
                DocumentPageText(
                    document=document,
                    page_number=1,
                    text_content="La empresa adjudicataria en concepto de pagos salariales debera presentar constancias.",
                    extraction_method="pdf_native_pypdf",
                ),
            ]
        )
        session.flush()
        session.add(
            ExtractedFact(
                extraction_run_id=extraction_run.id,
                document_id=document.id,
                fact_name="award_supplier_name",
                fact_value="empresa adjudicataria en concepto de pagos salariales",
                fact_value_text="empresa adjudicataria en concepto de pagos salariales",
                source_snippet="La empresa adjudicataria en concepto de pagos salariales debera presentar constancias.",
                page_from=1,
                page_to=1,
                confidence=0.95,
                extractor_name="deterministic_rules_v1",
            )
        )
        session.commit()
        session.refresh(tender)
        return tender


def seed_tender_fact_buyer_only_fixture(session_manager: StubSessionManager) -> Tender:
    with session_manager.session() as session:
        supplier = Supplier(
            tax_id="213054160019",
            name="BANCO DE PREVISION SOCIAL",
            normalized_name="BANCO DE PREVISION SOCIAL",
            rupe_status="ACTIVO",
        )
        tender = Tender(
            external_id="arce-current-calls:buyer-only-fact",
            title="Tender con fact buyer-side",
            status="active",
            published_at=datetime(2026, 4, 10, 9, 0, tzinfo=UTC),
        )
        document = Document(
            tender=tender,
            document_type="pliego",
            file_name="pliego_buyer_fact.pdf",
            title="Pliego buyer fact",
            source_url="https://example.test/pliego_buyer_fact.pdf",
            storage_path="docs/pliego_buyer_fact.pdf",
            sha256="4" * 64,
            mime_type="application/pdf",
            downloaded_at=datetime(2026, 4, 10, 10, 0, tzinfo=UTC),
        )
        extraction_run = ExtractionRun(
            extractor_name="deterministic_rules_v1",
            status="completed",
            started_at=datetime(2026, 4, 10, 9, 45, tzinfo=UTC),
            finished_at=datetime(2026, 4, 10, 9, 46, tzinfo=UTC),
            documents_seen=1,
            facts_written=3,
        )
        session.add_all([supplier, tender, document, extraction_run])
        session.flush()
        session.add_all(
            [
                ExtractedFact(
                    extraction_run_id=extraction_run.id,
                    document_id=document.id,
                    fact_name="organismo",
                    fact_value="BANCO DE PREVISION SOCIAL",
                    fact_value_text="BANCO DE PREVISION SOCIAL",
                    source_snippet="Organismo: BANCO DE PREVISION SOCIAL",
                    page_from=1,
                    page_to=1,
                    confidence=0.95,
                    extractor_name="deterministic_rules_v1",
                ),
                ExtractedFact(
                    extraction_run_id=extraction_run.id,
                    document_id=document.id,
                    fact_name="supplier_tax_id",
                    fact_value="213054160019",
                    fact_value_text="213054160019",
                    source_snippet="Las facturas deberan contener la siguiente informacion: Razon Social: BANCO DE PREVISION SOCIAL. RUT: 213054160019.",
                    page_from=1,
                    page_to=1,
                    confidence=0.92,
                    extractor_name="deterministic_rules_v1",
                ),
                ExtractedFact(
                    extraction_run_id=extraction_run.id,
                    document_id=document.id,
                    fact_name="supplier_name",
                    fact_value="BANCO DE PREVISION SOCIAL",
                    fact_value_text="BANCO DE PREVISION SOCIAL",
                    source_snippet="Las facturas deberan contener la siguiente informacion: Razon Social: BANCO DE PREVISION SOCIAL. RUT: 213054160019.",
                    page_from=1,
                    page_to=1,
                    confidence=0.88,
                    extractor_name="deterministic_rules_v1",
                ),
            ]
        )
        session.commit()
        session.refresh(tender)
        return tender


def build_client(session_manager: StubSessionManager) -> TestClient:
    app = create_app()
    app.dependency_overrides[tender_dependencies.get_tender_query_service] = lambda: TenderQueryService(session_manager)
    app.dependency_overrides[supplier_dependencies.get_supplier_query_service] = lambda: SupplierQueryService(session_manager)
    app.dependency_overrides[supplier_dependencies.get_entity_resolution_service] = lambda: EntityResolutionService(session_manager)
    app.dependency_overrides[supplier_dependencies.get_procurement_enrichment_sync_service] = lambda: StubEnrichmentSyncService(session_manager)
    app.dependency_overrides[observable_intelligence_dependencies.get_institutional_observable_intelligence_service] = (
        lambda: InstitutionalObservableIntelligenceService(session_manager)
    )
    return TestClient(app)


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


def supplier_view_id_for_tax_id(session_manager: StubSessionManager, tax_id: str) -> str:
    with session_manager.session() as session:
        supplier = session.scalar(select(Supplier).where(Supplier.tax_id == tax_id))
        assert supplier is not None
        supplier_view = session.scalar(select(SupplierView).where(SupplierView.supplier_id == supplier.id))
        assert supplier_view is not None
        return str(supplier_view.id)


def test_sync_jobs_persist_rupe_bcu_tcr_and_dgi() -> None:
    session_manager = build_session_manager()
    service = StubEnrichmentSyncService(session_manager)

    rupe = service.sync_rupe_snapshot()
    awards = service.sync_arce_awards_history(years=[2025])
    bcu = service.sync_bcu_fx_rates()
    tcr = service.sync_tcr_resolutions(queries=["Ministerio"], limit_per_query=5)
    dgi_first = service.sync_dgi_certificate_status(tax_ids=["216684990015"], limit=1)
    dgi_second = service.sync_dgi_certificate_status(tax_ids=["216684990015"], limit=1)

    assert rupe.records_written == 1
    assert awards.records_written == 1
    assert bcu.records_written >= 4
    assert tcr.records_written == 1
    assert dgi_first.records_written == 1
    assert dgi_second.records_written == 0

    with session_manager.session() as session:
        supplier = session.scalar(select(Supplier).where(Supplier.tax_id == "216684990015"))
        award = session.scalar(select(SupplierAwardHistory).where(SupplierAwardHistory.supplier_tax_id == "216684990015"))
        usd_rate = session.scalar(select(FxRate).where(FxRate.currency_code == "USD", FxRate.rate_date == date(2026, 4, 10)))
        resolution = session.scalar(select(TcrResolution).where(TcrResolution.external_id == "39546"))

    assert supplier is not None
    assert supplier.name == "ACME SA"
    assert supplier.rupe_status == "ACTIVO"
    assert supplier.dgi_cert_status == "valid"
    assert award is not None
    assert award.buyer_name == "UTE"
    assert award.amount == 80446.0
    assert usd_rate is not None
    assert round(usd_rate.rate_to_uyu, 3) == 40.223
    assert resolution is not None
    assert "Ministerio de Economía y Finanzas" in (resolution.organization_name or "")


def test_supplier_and_tender_enrichment_endpoints_return_useful_context() -> None:
    session_manager = build_session_manager()
    seed_tender_enrichment_fixture(session_manager)
    seed_identity_projection(session_manager)
    client = build_client(session_manager)
    supplier_view_id = supplier_view_id_for_tax_id(session_manager, "216684990015")

    suppliers_response = client.get("/api/v1/suppliers")
    supplier_detail = client.get("/api/v1/suppliers/by-rut/216684990015")
    supplier_awards = client.get(f"/api/v1/suppliers/{supplier_view_id}/awards?limit=5")
    tender_list = client.get("/api/v1/tenders")
    tender_enrichment = client.get("/api/v1/tenders/arce-current-calls:enrichment/enrichment")

    assert suppliers_response.status_code == 200
    assert supplier_detail.status_code == 200
    assert supplier_awards.status_code == 200
    assert tender_list.status_code == 200
    assert tender_enrichment.status_code == 200

    supplier_item = suppliers_response.json()["items"][0]
    assert supplier_item["tax_id"] == "216684990015"
    assert supplier_item["tender_count"] == 1

    detail_payload = supplier_detail.json()
    assert detail_payload["rupe_status"] == "ACTIVO"
    assert detail_payload["dgi_cert_status"] == "valid"

    awards_payload = supplier_awards.json()
    assert 1 <= len(awards_payload["items"]) <= 5
    assert any(item["source_type"] == "arce_ocds_historico" and item["amount_uyu"] == 40223.0 for item in awards_payload["items"])

    tender_payload = tender_list.json()["items"][0]
    assert tender_payload["primary_supplier_tax_id"] == "216684990015"
    assert tender_payload["amount_uyu"] == 40223.0
    assert tender_payload["tcr_signal_count"] == 1

    enrichment_payload = tender_enrichment.json()
    assert enrichment_payload["amount_conversion_status"] == "converted"
    assert enrichment_payload["amount_uyu"] == 40223.0
    assert enrichment_payload["suppliers"][0]["rupe_status"] == "ACTIVO"
    assert enrichment_payload["suppliers"][0]["link_basis"] == "fact_tax_id"
    assert enrichment_payload["suppliers"][0]["source_snippet"]
    assert enrichment_payload["suppliers"][0]["historical_award_count"] == 1
    assert enrichment_payload["suppliers"][0]["historical_amount_uyu"] == 40223.0
    assert enrichment_payload["supplier_evidence_documents"][0]["strongest_supplier_fact_name"] == "supplier_tax_id"
    assert enrichment_payload["supplier_evidence_documents"][0]["strongest_supplier_fact_confidence"] == 0.92
    assert enrichment_payload["supplier_evidence_documents"][0]["strongest_supplier_fact_grade"] == "linker_grade"
    assert enrichment_payload["supplier_evidence_documents"][0]["strongest_supplier_fact_reason"] == "RUT explicito en contexto de proveedor."
    assert enrichment_payload["supplier_evidence_documents"][0]["strongest_supplier_fact_value"] == "216684990015"
    assert enrichment_payload["supplier_evidence_documents"][0]["low_value_document"] is True
    assert enrichment_payload["supplier_evidence_documents"][0]["adjudication_candidate"] is False
    assert "216684990015" in enrichment_payload["supplier_evidence_documents"][0]["strongest_supplier_fact_snippet"]
    assert enrichment_payload["tcr_signals"][0]["match_basis"] == "organization_name_heuristic"


def test_internal_tcr_observable_intelligence_overview_uses_second_adapter_read_only() -> None:
    session_manager = build_session_manager()
    seed_tender_enrichment_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/internal/observable-intelligence/tcr-overview?tender_id=arce-current-calls:enrichment")

    assert response.status_code == 200
    payload = response.json()
    assert payload["vertical"] == "institutional_tcr"
    assert payload["context_type"] == "tender"
    assert payload["overview"]["coverage"]["sources_available"] == ["tcr_resolutions"]
    assert payload["overview"]["confidence_level"] == "partial"
    assert "contexto institucional parcial" in payload["overview"]["summary"].lower()
    assert any("evidencia visible" in note.lower() for note in payload["overview"]["coverage"]["notes"])
    assert any(block["key"] == "institutional_context" for block in payload["overview"]["blocks"])
    institutional_block = next(block for block in payload["overview"]["blocks"] if block["key"] == "institutional_context")
    assert institutional_block["signals"]
    assert institutional_block["signals"][0]["evidence"]["href"].startswith("https://www.tcr.gub.uy/")


def test_internal_tcr_observable_intelligence_overview_degrades_honestly_without_matches() -> None:
    session_manager = build_session_manager()
    seed_tender_enrichment_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/internal/observable-intelligence/tcr-overview?organization_name=Administracion Nacional de Puertos")

    assert response.status_code == 200
    payload = response.json()
    assert payload["overview"]["confidence_level"] == "insufficient"
    assert payload["overview"]["coverage"]["sources_missing"] == ["tcr_resolutions"]
    assert payload["overview"]["deep_links"] == []
    assert "contexto institucional suficiente" in payload["overview"]["summary"].lower()
    assert any("no se observo contexto suficiente" in note.lower() for note in payload["overview"]["coverage"]["notes"])
    assert any(
        "No se observaron datos suficientes de resoluciones TCR" in warning["message"]
        for warning in payload["overview"]["warnings"]
    )


def test_admin_enrichment_sync_endpoints_execute_controlled_runs() -> None:
    session_manager = build_session_manager()
    client = build_client(session_manager)

    rupe = client.post("/api/v1/admin/enrichment/rupe/sync")
    awards = client.post("/api/v1/admin/enrichment/awards-history/sync?year=2025")
    bcu = client.post("/api/v1/admin/enrichment/bcu/sync")
    tcr = client.post("/api/v1/admin/enrichment/tcr/sync?query=Ministerio&limit_per_query=5")
    dgi = client.post("/api/v1/admin/enrichment/dgi/sync?tax_id=216684990015&limit=1")

    assert rupe.status_code == 200
    assert awards.status_code == 200
    assert bcu.status_code == 200
    assert tcr.status_code == 200
    assert dgi.status_code == 200
    assert rupe.json()["records_written"] == 1
    assert awards.json()["records_written"] == 1
    assert bcu.json()["records_written"] >= 4
    assert tcr.json()["records_written"] == 1
    assert dgi.json()["status"] == "ok"


def test_supplier_awards_endpoint_prefers_sovereign_awards_history_when_available() -> None:
    session_manager = build_session_manager()
    service = StubEnrichmentSyncService(session_manager)
    service.sync_rupe_snapshot()
    service.sync_bcu_fx_rates()
    service.sync_arce_awards_history(years=[2025])
    seed_identity_projection(session_manager)
    client = build_client(session_manager)
    supplier_view_id = supplier_view_id_for_tax_id(session_manager, "216684990015")

    detail = client.get("/api/v1/suppliers/by-rut/216684990015")
    awards = client.get(f"/api/v1/suppliers/{supplier_view_id}/awards")

    assert detail.status_code == 200
    assert awards.status_code == 200
    detail_payload = detail.json()
    awards_payload = awards.json()
    assert detail_payload["award_count"] == 1
    assert detail_payload["historical_amount_uyu"] == 80446.0
    assert detail_payload["frequent_organizations"][0]["value"] == "UTE"
    assert awards_payload["items"][0]["source_type"] == "arce_ocds_historico"
    assert awards_payload["items"][0]["amount_reference"] == 80446.0
    assert awards_payload["items"][0]["amount_currency"] == "UYU"
    assert awards_payload["items"][0]["amount_uyu"] == 80446.0


def test_supplier_awards_endpoint_limits_large_payloads() -> None:
    session_manager = build_session_manager()
    seed_tender_enrichment_fixture(session_manager)
    seed_identity_projection(session_manager)
    client = build_client(session_manager)
    supplier_view_id = supplier_view_id_for_tax_id(session_manager, "216684990015")

    awards = client.get(f"/api/v1/suppliers/{supplier_view_id}/awards?limit=1")

    assert awards.status_code == 200
    assert len(awards.json()["items"]) == 1


def test_tender_enrichment_resolves_supplier_from_document_text_when_facts_are_missing() -> None:
    session_manager = build_session_manager()
    seed_tender_page_text_supplier_fixture(session_manager)
    client = build_client(session_manager)

    enrichment = client.get("/api/v1/tenders/arce-current-calls:page-text-link/enrichment")

    assert enrichment.status_code == 200
    payload = enrichment.json()
    assert payload["suppliers"][0]["tax_id"] == "216684990015"
    assert payload["suppliers"][0]["link_basis"] == "document_text_tax_id"
    assert payload["suppliers"][0]["historical_award_count"] == 1
    assert payload["suppliers"][0]["historical_amount_uyu"] == 2000.0
    assert "216684990015" in payload["suppliers"][0]["source_snippet"]
    assert payload["supplier_evidence_documents"][0]["source_label"] == "Adjunto proveedor adjudicatario"
    assert payload["supplier_evidence_documents"][0]["source_link_context"] == "xml:aclaraciones_adj/aclaracion/@texto"
    assert payload["supplier_evidence_documents"][0]["resolution_classification"] == "real_adjudication"
    assert payload["supplier_evidence_documents"][0]["targeting_entry_name"] == "Acta adjudicacion.xlsx"
    assert payload["supplier_evidence_documents"][0]["targeting_entry_bucket"] == "adjudication_candidate"
    assert payload["supplier_evidence_documents"][0]["targeting_entry_rank"] == 1
    assert payload["supplier_evidence_documents"][0]["targeting_entry_resolution_classification"] == "real_adjudication"


def test_tender_enrichment_does_not_link_buyer_rut_as_supplier() -> None:
    session_manager = build_session_manager()
    seed_tender_page_text_buyer_only_fixture(session_manager)
    client = build_client(session_manager)

    enrichment = client.get("/api/v1/tenders/arce-current-calls:buyer-only-text/enrichment")

    assert enrichment.status_code == 200
    assert enrichment.json()["suppliers"] == []


def test_tender_enrichment_marks_award_tax_id_as_linker_grade() -> None:
    session_manager = build_session_manager()
    seed_tender_award_tax_fact_fixture(session_manager)
    client = build_client(session_manager)

    enrichment = client.get("/api/v1/tenders/arce-current-calls:award-tax-fact/enrichment")

    assert enrichment.status_code == 200
    payload = enrichment.json()
    assert payload["suppliers"][0]["tax_id"] == "216684990015"
    assert payload["suppliers"][0]["source_fact"] == "award_supplier_tax_id"
    assert payload["suppliers"][0]["link_basis"] == "fact_tax_id"
    assert payload["supplier_evidence_documents"][0]["strongest_supplier_fact_name"] == "award_supplier_tax_id"
    assert payload["supplier_evidence_documents"][0]["strongest_supplier_fact_grade"] == "linker_grade"
    assert payload["supplier_evidence_documents"][0]["strongest_supplier_fact_reason"] == "RUT explicito en contexto de adjudicacion."
    assert payload["supplier_evidence_documents"][0]["adjudication_candidate"] is True
    assert payload["supplier_evidence_documents"][0]["resolution_classification"] == "real_adjudication"
    assert "adjudic" in (payload["supplier_evidence_documents"][0]["adjudication_hint"] or "")


def test_tender_enrichment_does_not_link_buyer_fact_tax_id_as_supplier() -> None:
    session_manager = build_session_manager()
    seed_tender_fact_buyer_only_fixture(session_manager)
    client = build_client(session_manager)

    enrichment = client.get("/api/v1/tenders/arce-current-calls:buyer-only-fact/enrichment")

    assert enrichment.status_code == 200
    payload = enrichment.json()
    assert payload["suppliers"] == []
    assert payload["supplier_evidence_documents"][0]["evidence_status"] == "buyer_context_only"


def test_tender_enrichment_filters_generic_award_supplier_name_facts() -> None:
    session_manager = build_session_manager()
    seed_tender_generic_award_name_fact_fixture(session_manager)
    client = build_client(session_manager)

    enrichment = client.get("/api/v1/tenders/arce-current-calls:generic-award-name-fact/enrichment")

    assert enrichment.status_code == 200
    payload = enrichment.json()
    assert payload["suppliers"] == []
    assert payload["supplier_evidence_documents"][0]["evidence_status"] == "no_supplier_evidence"
    assert payload["supplier_evidence_documents"][0]["strongest_supplier_fact_name"] is None


def test_suppliers_endpoint_handles_rupe_only_records_without_activity() -> None:
    session_manager = build_session_manager()
    service = StubEnrichmentSyncService(session_manager)
    service.sync_rupe_snapshot()
    seed_identity_projection(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/suppliers?limit=10")

    assert response.status_code == 200
    payload = response.json()
    assert payload["items"][0]["tax_id"] == "216684990015"
    assert payload["items"][0]["tender_count"] == 0
    assert payload["items"][0]["award_count"] == 0


def test_supplier_alias_by_rut_returns_procurement_resource_via_resolver() -> None:
    session_manager = build_session_manager()
    seed_tender_enrichment_fixture(session_manager)
    seed_identity_projection(session_manager)
    client = build_client(session_manager)
    supplier_view_id = supplier_view_id_for_tax_id(session_manager, "216684990015")

    entity_response = client.get(f"/api/v1/entities/{supplier_view_id}")
    supplier_response = client.get(f"/api/v1/suppliers/{supplier_view_id}")
    alias_response = client.get("/api/v1/suppliers/by-rut/21.668.499-0015")

    assert entity_response.status_code == 200
    assert supplier_response.status_code == 200
    assert alias_response.status_code == 200
    assert entity_response.json()["entity_id"] == supplier_view_id
    assert entity_response.json()["procurement"]["supplier_view_id"] == supplier_view_id
    assert supplier_response.json()["tax_id"] == "216684990015"
    assert alias_response.json()["tax_id"] == "216684990015"


def test_supplier_alias_by_rut_returns_not_found_with_empty_candidates_when_identifier_was_not_bound() -> None:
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
        session.add_all(
            [
                Supplier(
                    tax_id="219999990019",
                    name="Biomedica A",
                    normalized_name="BIOMEDICA A",
                ),
                Supplier(
                    tax_id="21.999.999/0019",
                    name="Biomedica B",
                    normalized_name="BIOMEDICA B",
                ),
            ]
        )
        session.commit()
    seed_identity_projection(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/suppliers/by-rut/219999990019")

    assert response.status_code == 404
    payload = response.json()["detail"]
    assert payload["status"] == "not_found"
    assert payload["normalized_value"] == "219999990019"
    assert payload["candidates"] == []
    with session_manager.session() as session:
        review = session.scalar(select(EntityMatchReview).where(EntityMatchReview.normalized_value == "219999990019"))
        assert review is not None


def test_supplier_alias_by_rut_returns_candidates_when_resolution_needs_review() -> None:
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
        entity_a = Entity(canonical_name="Biomedica A", normalized_name="BIOMEDICA A", metadata_json={})
        entity_b = Entity(canonical_name="Biomedica B", normalized_name="BIOMEDICA B", metadata_json={})
        session.add_all([entity_a, entity_b])
        session.flush()
        session.add_all(
            [
                EntityIdentifier(
                    entity_id=entity_a.id,
                    scheme_code="rut_uy",
                    raw_value="219999990019",
                    normalized_value="219999990019",
                    is_primary=True,
                    is_active=True,
                    review_status="confirmed",
                    metadata_json={},
                ),
                EntityIdentifier(
                    entity_id=entity_b.id,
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
    client = build_client(session_manager)

    response = client.get("/api/v1/suppliers/by-rut/219999990019")

    assert response.status_code == 404
    payload = response.json()["detail"]
    assert payload["status"] == "needs_review"
    assert payload["normalized_value"] == "219999990019"
    assert len(payload["candidates"]) == 2
    assert {item["canonical_name"] for item in payload["candidates"]} == {"Biomedica A", "Biomedica B"}


def test_supplier_alias_by_rut_returns_not_found_with_empty_candidates() -> None:
    session_manager = build_session_manager()
    seed_tender_enrichment_fixture(session_manager)
    seed_identity_projection(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/suppliers/by-rut/210231300018")

    assert response.status_code == 404
    payload = response.json()["detail"]
    assert payload["status"] == "not_found"
    assert payload["normalized_value"] == "210231300018"
    assert payload["candidates"] == []


def test_dgi_faults_are_classified_as_explicitly_degraded() -> None:
    session_manager = build_session_manager()
    service = ProcurementEnrichmentSyncService(session_manager)

    result = service._parse_dgi_response(
        """<?xml version='1.0' ?>
<env:Envelope xmlns:env='http://schemas.xmlsoap.org/soap/envelope/'>
<env:Body>
<env:Fault>
<faultcode>env:Client</faultcode>
<faultstring>Internal Error</faultstring>
</env:Fault>
</env:Body>
</env:Envelope>"""
    )

    assert result["status"] == "official_service_fault"


def test_bcu_sync_falls_back_to_explicit_degraded_transport_when_tls_chain_is_broken() -> None:
    class BcuTlsFallbackService(StubEnrichmentSyncService):
        def _fetch_text_with_transport(
            self,
            url: str,
            accept: str | None = None,
            *,
            allow_insecure_retry: bool = False,
        ) -> tuple[str, str]:
            if "Cotizaciones" not in url:
                return super()._fetch_text_with_transport(url, accept=accept, allow_insecure_retry=allow_insecure_retry)
            if allow_insecure_retry:
                return BCU_HTML, "degraded_unverified_tls"
            raise URLError(ssl.SSLCertVerificationError("broken chain"))

    session_manager = build_session_manager()
    service = BcuTlsFallbackService(session_manager)

    result = service.sync_bcu_fx_rates()

    assert result.status == "ok"
    assert result.metadata["transport_mode"] == "degraded_unverified_tls"
    with session_manager.session() as session:
        usd_rate = session.scalar(select(FxRate).where(FxRate.currency_code == "USD", FxRate.rate_date == date(2026, 4, 10)))
    assert usd_rate is not None
    assert usd_rate.metadata_json["transport_mode"] == "degraded_unverified_tls"


def test_rupe_upsert_chunks_large_postgres_batches_before_hitting_parameter_limit() -> None:
    service = ProcurementEnrichmentSyncService(build_session_manager())
    executed = []

    class FakeSession:
        bind = SimpleNamespace(dialect=SimpleNamespace(name="postgresql"))

        def execute(self, statement):
            executed.append(statement)

        def flush(self):
            return None

    rows = [
        {
            "tax_id": f"{index:011d}",
            "identity_source": "rupe",
            "name": f"Supplier {index}",
            "normalized_name": f"SUPPLIER {index}",
            "rupe_status": "ACTIVO",
            "rupe_country": "URUGUAY",
            "rupe_address": "Address",
            "rupe_locality": "Montevideo",
            "rupe_department": "Montevideo",
            "rupe_snapshot_id": None,
            "rupe_raw_record_id": None,
            "rupe_updated_at": datetime(2026, 4, 12, tzinfo=UTC),
            "rupe_metadata_json": {},
        }
        for index in range(5000)
    ]

    written = service._upsert_rupe_batch(FakeSession(), rows)

    assert written == 5000
    assert len(executed) >= 2


def test_rupe_upsert_deduplicates_duplicate_tax_ids_within_same_postgres_batch() -> None:
    service = ProcurementEnrichmentSyncService(build_session_manager())
    executed = []

    class FakeSession:
        bind = SimpleNamespace(dialect=SimpleNamespace(name="postgresql"))

        def execute(self, statement):
            executed.append(statement)

        def flush(self):
            return None

    rows = [
        {
            "tax_id": "216684990015",
            "identity_source": "rupe",
            "name": "First",
            "normalized_name": "FIRST",
            "rupe_status": "ACTIVO",
            "rupe_country": "URUGUAY",
            "rupe_address": "Address 1",
            "rupe_locality": "Montevideo",
            "rupe_department": "Montevideo",
            "rupe_snapshot_id": None,
            "rupe_raw_record_id": None,
            "rupe_updated_at": datetime(2026, 4, 12, tzinfo=UTC),
            "rupe_metadata_json": {},
        },
        {
            "tax_id": "216684990015",
            "identity_source": "rupe",
            "name": "Second",
            "normalized_name": "SECOND",
            "rupe_status": "INACTIVO",
            "rupe_country": "URUGUAY",
            "rupe_address": "Address 2",
            "rupe_locality": "Montevideo",
            "rupe_department": "Montevideo",
            "rupe_snapshot_id": None,
            "rupe_raw_record_id": None,
            "rupe_updated_at": datetime(2026, 4, 12, tzinfo=UTC),
            "rupe_metadata_json": {},
        },
    ]

    written = service._upsert_rupe_batch(FakeSession(), rows)

    assert written == 1
    assert len(executed) == 1
