from __future__ import annotations

from contextlib import contextmanager
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.dependencies import admin as admin_dependencies
from app.main import create_app
from app.services.admin import OperationsSummaryService
from procurement_db.base import Base
from procurement_db.models import (
    Alert,
    Document,
    DocumentPageText,
    ExtractedFact,
    ExtractionRun,
    IngestionRun,
    SourceSystem,
    Tender,
    TenderScore,
    WorkflowTask,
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


def seed_operations_fixture(session_manager: StubSessionManager) -> dict[str, str]:
    now = datetime(2026, 4, 9, 12, 0, tzinfo=UTC)
    with session_manager.session() as session:
        source_ingest = SourceSystem(code="arce_current_calls", name="ARCE current calls", base_url="https://example.test", active=True)
        source_docs = SourceSystem(
            code="arce_tender_documents",
            name="ARCE tender documents",
            base_url="https://www.comprasestatales.gub.uy/Pliegos",
            active=True,
        )

        tender_one = Tender(
            external_id="arce-current-calls:ops-1",
            title="Tender ops uno",
            status="active",
            source_record_id="ops-1",
            published_at=now - timedelta(days=2),
            closing_at=now + timedelta(days=10),
        )
        tender_two = Tender(
            external_id="arce-current-calls:ops-2",
            title="Tender ops dos",
            status="active",
            source_record_id="ops-2",
            published_at=now - timedelta(days=1),
            closing_at=now + timedelta(days=5),
        )

        document_one = Document(
            tender=tender_one,
            document_type="pliego",
            file_name="pliego_ops_1.pdf",
            title="Pliego principal",
            source_url="https://www.comprasestatales.gub.uy/Pliegos/pliego_ops_1.pdf",
            storage_path="arce_current_calls/ops-1/pliego/pliego_ops_1.pdf",
            sha256="a" * 64,
            mime_type="application/pdf",
            downloaded_at=now,
            content_bytes=b"a" * 1024,
            text_extraction_status="completed",
            text_extracted_at=now + timedelta(minutes=5),
        )
        document_two = Document(
            tender=tender_one,
            document_type="aclaracion_llamado",
            file_name="aclaracion_ops_1.docx",
            title="Aclaracion uno",
            metadata_json={"source_label": "Resolucion de adjudicacion complementaria"},
            source_url="https://www.comprasestatales.gub.uy/Aclaraciones/aclaracion_ops_1.docx",
            storage_path="arce_current_calls/ops-1/aclaraciones/aclaracion_ops_1.docx",
            sha256="b" * 64,
            mime_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            downloaded_at=now - timedelta(hours=1),
            content_bytes=b"b" * 4096,
            text_extraction_status="pending",
            text_extraction_error="not yet processed",
        )
        document_three = Document(
            tender=tender_two,
            document_type="pliego",
            file_name="pliego_ops_2.pdf",
            title="Pliego tender dos",
            source_url="https://www.comprasestatales.gub.uy/Pliegos/pliego_ops_2.pdf",
            storage_path="arce_current_calls/ops-2/pliego/pliego_ops_2.pdf",
            sha256="c" * 64,
            mime_type="application/pdf",
            downloaded_at=now - timedelta(hours=2),
            content_bytes=b"c" * 2048,
            text_extraction_status="completed",
            text_extracted_at=now - timedelta(hours=1, minutes=30),
        )

        extraction_run = ExtractionRun(
            extractor_name="deterministic_rules_v1",
            status="completed",
            started_at=now - timedelta(minutes=20),
            finished_at=now - timedelta(minutes=18),
            documents_seen=2,
            facts_written=2,
        )

        session.add_all(
            [
                source_ingest,
                source_docs,
                tender_one,
                tender_two,
                document_one,
                document_two,
                document_three,
                DocumentPageText(
                    document=document_one,
                    page_number=1,
                    text_content="contenido pagina 1",
                    extraction_method="pdf_native_pypdf",
                ),
                DocumentPageText(
                    document=document_three,
                    page_number=1,
                    text_content="contenido pagina tender dos",
                    extraction_method="pdf_native_pypdf",
                ),
                ExtractedFact(
                    extraction_run=extraction_run,
                    document=document_one,
                    fact_name="organismo",
                    fact_value="Ministerio test",
                    fact_value_text="Ministerio test",
                    fact_value_num=None,
                    unit=None,
                    source_snippet="organismo ministerio test",
                    page_from=1,
                    page_to=1,
                    confidence=0.99,
                    extractor_name="deterministic_rules_v1",
                ),
                ExtractedFact(
                    extraction_run=extraction_run,
                    document=document_one,
                    fact_name="criterio_precio",
                    fact_value="si",
                    fact_value_text="Si",
                    fact_value_num=None,
                    unit=None,
                    source_snippet="criterio precio",
                    page_from=1,
                    page_to=1,
                    confidence=0.98,
                    extractor_name="deterministic_rules_v1",
                ),
                TenderScore(
                    tender=tender_one,
                    scorer_name="deterministic_tender_score_v1",
                    opportunity_score=75.0,
                    opportunity_bucket="high",
                    risk_score=30.0,
                    risk_bucket="low",
                    reasons_json=[],
                    scored_at=now + timedelta(minutes=10),
                ),
                Alert(
                    tender=tender_one,
                    alert_type="opportunity_score_high",
                    severity="medium",
                    message="Tender prioritario",
                    payload_json={},
                    triggered_at=now + timedelta(minutes=11),
                    updated_at=now + timedelta(minutes=12),
                ),
                WorkflowTask(
                    tender=tender_one,
                    task_type="prioritize_high_opportunity_tender",
                    title="Priorizar tender",
                    status="open",
                    payload_json={},
                    updated_at=now + timedelta(minutes=13),
                ),
                IngestionRun(
                    source_system=source_ingest,
                    status="completed",
                    started_at=now - timedelta(days=2),
                    finished_at=now - timedelta(days=2, minutes=-5),
                    records_seen=10,
                    records_written=10,
                    metadata_json={"source_code": "arce_current_calls"},
                ),
                IngestionRun(
                    source_system=source_docs,
                    status="completed",
                    started_at=now - timedelta(minutes=30),
                    finished_at=now - timedelta(minutes=15),
                    records_seen=2,
                    records_written=3,
                    metadata_json={
                        "source_code": "arce_tender_documents",
                        "documents_detected": 5,
                        "documents_written": 3,
                        "documents_downloaded": 3,
                        "documents_failed": 2,
                        "documents_skipped": 1,
                        "documents_unchanged": 1,
                        "documents_timeout": 1,
                        "documents_deferred_large_file": 1,
                        "documents_blocked_by_policy": 1,
                        "documents_sample_only": 0,
                        "documents_deduplicated": 0,
                        "mb_downloaded": 0.01,
                        "document_events": [
                            {
                                "tender_external_id": tender_one.external_id,
                                "source_url": "https://www.comprasestatales.gub.uy/Pliegos/pliego_ops_1.pdf",
                                "file_name": "pliego_ops_1.pdf",
                                "status": "downloaded",
                                "size_bytes": 1024,
                            },
                            {
                                "tender_external_id": tender_two.external_id,
                                "source_url": "https://www.comprasestatales.gub.uy/Pliegos/timeout_ops_2.pdf",
                                "file_name": "timeout_ops_2.pdf",
                                "status": "timeout",
                                "detail": "document download exceeded 20s wall-clock timeout",
                            },
                            {
                                "tender_external_id": tender_two.external_id,
                                "source_url": "https://www.comprasestatales.gub.uy/Pliegos/paquete_ops_2.zip",
                                "file_name": "paquete_ops_2.zip",
                                "status": "deferred_large_file",
                                "detail": "zip potencialmente pesado; priorizar segun score antes de descargar completo",
                                "size_bytes": 125829120,
                            },
                            {
                                "tender_external_id": tender_one.external_id,
                                "source_url": "https://www.comprasestatales.gub.uy/Aclaraciones/ficha_ops_1.html",
                                "file_name": "ficha_ops_1.html",
                                "status": "blocked_by_policy",
                                "detail": "recurso interesante pero sin justificacion suficiente para descargar ahora",
                                "size_bytes": 8192,
                            },
                            {
                                "tender_external_id": tender_one.external_id,
                                "source_url": "https://www.comprasestatales.gub.uy/Aclaraciones/fallo_ops_1.pdf",
                                "file_name": "fallo_ops_1.pdf",
                                "status": "failed",
                                "detail": "404 not found",
                            },
                        ],
                        "failed_documents": [
                            {
                                "tender_external_id": tender_two.external_id,
                                "source_url": "https://www.comprasestatales.gub.uy/Pliegos/timeout_ops_2.pdf",
                                "file_name": "timeout_ops_2.pdf",
                                "error_type": "TimeoutError",
                                "error": "document download exceeded 20s wall-clock timeout",
                            },
                            {
                                "tender_external_id": tender_one.external_id,
                                "source_url": "https://www.comprasestatales.gub.uy/Aclaraciones/fallo_ops_1.pdf",
                                "error_type": "HTTPError",
                                "error": "404 not found",
                            },
                        ],
                    },
                ),
                extraction_run,
            ]
        )
        session.commit()
        return {"tender_one_id": str(tender_one.id), "tender_two_id": str(tender_two.id)}


def build_client(session_manager: StubSessionManager) -> TestClient:
    app = create_app()
    app.dependency_overrides[admin_dependencies.get_operations_summary_service] = lambda: OperationsSummaryService(session_manager)
    return TestClient(app)


def test_admin_operations_summary_endpoint() -> None:
    session_manager = build_session_manager()
    seed_operations_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/admin/operations/summary?run_limit=5")

    assert response.status_code == 200
    payload = response.json()
    assert payload["kpis"]["tenders_total"] == 2
    assert payload["kpis"]["documents_total"] == 3
    assert payload["kpis"]["documents_adjudication_candidates"] == 0
    assert payload["kpis"]["documents_administrative_resolution_like"] == 1
    assert payload["kpis"]["documents_with_archive_entry_metadata"] == 0
    assert payload["kpis"]["documents_low_value"] == 2
    assert payload["documents"]["documents_with_text"] == 2
    assert payload["facts"]["total_facts"] == 2
    assert payload["downloads"]["failed_documents"] == 2
    assert payload["downloads"]["skipped_documents"] == 1
    assert payload["downloads"]["downloaded_documents"] == 3
    assert payload["downloads"]["timeout_documents"] == 1
    assert payload["downloads"]["deferred_large_file_documents"] == 1
    assert payload["downloads"]["blocked_by_policy_documents"] == 1
    assert any(run["job_code"] == "arce_tender_documents" for run in payload["recent_runs"])


def test_admin_dashboard_support_endpoints() -> None:
    session_manager = build_session_manager()
    ids = seed_operations_fixture(session_manager)
    client = build_client(session_manager)

    funnel = client.get("/api/v1/admin/pipeline/funnel")
    assert funnel.status_code == 200
    funnel_payload = funnel.json()
    assert [item["key"] for item in funnel_payload["stages"]] == [
        "tenders",
        "documents",
        "page_text",
        "facts",
        "scores",
        "alerts",
        "tasks",
    ]
    assert funnel_payload["stages"][2]["item_count"] == 2

    recent = client.get("/api/v1/admin/downloads/recent?limit=5")
    assert recent.status_code == 200
    recent_payload = recent.json()
    assert any(item["status"] == "downloaded" for item in recent_payload["items"])
    assert any(item["status"] == "timeout" for item in recent_payload["items"])
    assert any(item["status"] == "deferred_large_file" for item in recent_payload["items"])
    assert any(item["status"] == "blocked_by_policy" for item in recent_payload["items"])

    by_source = client.get("/api/v1/admin/downloads/by-source")
    assert by_source.status_code == 200
    by_source_payload = by_source.json()
    assert any(item["source_label"] == "www.comprasestatales.gub.uy/Pliegos" for item in by_source_payload["items"])

    by_type = client.get("/api/v1/admin/downloads/by-type")
    assert by_type.status_code == 200
    by_type_payload = by_type.json()
    assert any(item["extension"] == "pdf" for item in by_type_payload["items"])

    issues = client.get("/api/v1/admin/issues?limit=5")
    assert issues.status_code == 200
    issues_payload = issues.json()
    assert issues_payload["recent_timeouts"][0]["status"] == "timeout"
    assert any(item["status"] == "deferred_large_file" for item in issues_payload["governed_documents"])
    assert any(item["status"] == "blocked_by_policy" for item in issues_payload["governed_documents"])
    assert issues_payload["documents_without_text"][0]["status"] == "pending"
    assert issues_payload["tenders_without_facts"][0]["external_id"] == "arce-current-calls:ops-2"
    assert issues_payload["tenders_without_score"][0]["external_id"] == "arce-current-calls:ops-2"

    lineage = client.get(f"/api/v1/admin/tenders/{ids['tender_one_id']}/lineage")
    assert lineage.status_code == 200
    lineage_payload = lineage.json()
    assert lineage_payload["external_id"] == "arce-current-calls:ops-1"
    assert lineage_payload["stages"][1]["count"] == 2
    assert lineage_payload["score"]["opportunity_bucket"] == "high"
    assert lineage_payload["documents"][0]["text_page_count"] >= 0


def test_admin_tender_lineage_returns_404_for_unknown_tender() -> None:
    session_manager = build_session_manager()
    seed_operations_fixture(session_manager)
    client = build_client(session_manager)

    response = client.get("/api/v1/admin/tenders/does-not-exist/lineage")

    assert response.status_code == 404


def test_admin_ops_aggregations_do_not_select_document_blobs() -> None:
    session_manager = build_session_manager()
    seed_operations_fixture(session_manager)
    service = OperationsSummaryService(session_manager)
    engine = session_manager._session_factory.kw["bind"]
    statements: list[str] = []

    @event.listens_for(engine, "before_cursor_execute")
    def capture_sql(_conn, _cursor, statement, _parameters, _context, _executemany):
        statements.append(statement)

    try:
        service.get_recent_downloads(limit=5)
        service.get_downloads_by_source()
        service.get_downloads_by_type()
        service.get_issues(limit=5)
    finally:
        event.remove(engine, "before_cursor_execute", capture_sql)

    document_scan_statements = [
        statement
        for statement in statements
        if "FROM documents" in statement and "content_bytes AS" not in statement
    ]

    assert document_scan_statements
    assert any("length(documents.content_bytes)" in statement for statement in document_scan_statements)
    assert not any("documents.content_bytes AS documents_content_bytes" in statement for statement in statements)
