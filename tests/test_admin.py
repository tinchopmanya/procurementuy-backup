from __future__ import annotations

from contextlib import contextmanager
from datetime import UTC, datetime

from fastapi.testclient import TestClient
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


def seed_operations_fixture(session_manager: StubSessionManager) -> None:
    now = datetime(2026, 4, 9, 12, 0, tzinfo=UTC)
    with session_manager.session() as session:
        source_ingest = SourceSystem(code="arce_current_calls", name="ARCE current calls", base_url="https://example.test", active=True)
        source_docs = SourceSystem(code="arce_tender_documents", name="ARCE tender documents", base_url="https://example.test/docs", active=True)
        source_text = SourceSystem(code="document_text_extraction", name="Document text extraction", base_url="postgresql://documents", active=True)

        tender = Tender(
            external_id="arce-current-calls:ops-1",
            title="Tender ops",
            status="active",
            source_record_id="ops-1",
            published_at=now,
        )
        document = Document(
            tender=tender,
            document_type="pliego",
            file_name="pliego_ops.pdf",
            title="Pliego ops",
            source_url="https://example.test/pliego_ops.pdf",
            storage_path="arce_current_calls/ops-1/pliego/pliego_ops.pdf",
            sha256="a" * 64,
            mime_type="application/pdf",
            downloaded_at=now,
            content_bytes=b"pdf-binary",
            text_extraction_status="completed",
            text_extracted_at=now,
        )
        extraction_run = ExtractionRun(
            extractor_name="deterministic_rules_v1",
            status="completed",
            started_at=now,
            finished_at=now,
            documents_seen=1,
            facts_written=1,
        )
        session.add_all(
            [
                source_ingest,
                source_docs,
                source_text,
                tender,
                document,
                DocumentPageText(
                    document=document,
                    page_number=1,
                    text_content="contenido pagina 1",
                    extraction_method="pdf_native_pypdf",
                ),
                ExtractedFact(
                    extraction_run=extraction_run,
                    document=document,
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
                TenderScore(
                    tender=tender,
                    scorer_name="deterministic_tender_score_v1",
                    opportunity_score=75.0,
                    opportunity_bucket="high",
                    risk_score=30.0,
                    risk_bucket="low",
                    reasons_json=[],
                    scored_at=now,
                ),
                Alert(
                    tender=tender,
                    alert_type="opportunity_score_high",
                    severity="medium",
                    message="Tender prioritario",
                    payload_json={},
                    triggered_at=now,
                    updated_at=now,
                ),
                WorkflowTask(
                    tender=tender,
                    task_type="prioritize_high_opportunity_tender",
                    title="Priorizar tender",
                    status="open",
                    payload_json={},
                    updated_at=now,
                ),
                IngestionRun(
                    source_system=source_ingest,
                    status="completed",
                    started_at=now,
                    finished_at=now,
                    records_seen=10,
                    records_written=10,
                    metadata_json={"source_code": "arce_current_calls"},
                ),
                IngestionRun(
                    source_system=source_docs,
                    status="completed",
                    started_at=now,
                    finished_at=now,
                    records_seen=5,
                    records_written=1,
                    metadata_json={
                        "source_code": "arce_tender_documents",
                        "documents_detected": 2,
                        "documents_written": 1,
                        "documents_failed": 1,
                        "documents_deduplicated": 0,
                        "mb_downloaded": 1.25,
                    },
                ),
                IngestionRun(
                    source_system=source_text,
                    status="completed",
                    started_at=now,
                    finished_at=now,
                    records_seen=1,
                    records_written=1,
                    metadata_json={"source_code": "document_text_extraction", "documents_extracted": 1},
                ),
                extraction_run,
            ]
        )
        session.commit()


def test_admin_operations_summary_endpoint() -> None:
    session_manager = build_session_manager()
    seed_operations_fixture(session_manager)

    app = create_app()
    app.dependency_overrides[admin_dependencies.get_operations_summary_service] = lambda: OperationsSummaryService(session_manager)
    client = TestClient(app)

    response = client.get("/api/v1/admin/operations/summary?run_limit=5")

    assert response.status_code == 200
    payload = response.json()
    assert payload["pipeline"]["tenders_total"] == 1
    assert payload["pipeline"]["tenders_scored"] == 1
    assert payload["documents"]["total_documents"] == 1
    assert payload["documents"]["duplicate_rows"] == 0
    assert payload["documents"]["documents_with_text"] == 1
    assert payload["facts"]["total_facts"] == 1
    assert payload["facts"]["documents_with_facts"] == 1
    assert payload["facts"]["coverage_pct_documents_with_text"] == 100.0
    assert any(run["job_code"] == "arce_tender_documents" for run in payload["recent_runs"])
