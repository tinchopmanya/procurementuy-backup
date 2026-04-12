from __future__ import annotations

from contextlib import contextmanager
from datetime import UTC, datetime
import uuid

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.dependencies import discovery as discovery_dependencies
from app.main import create_app
from app.services.discovery import DiscoveryGovernanceService
from procurement_db.base import Base
from procurement_db.models import Document, DownloadDecision, DownloadRun, RawRecord, SourceSnapshot, SourceSystem, Tender
from worker.download_queue import DownloadQueueExecutionService
from worker.tender_documents import DownloadedDocument


RAW_TENDER_XML = """
<compra id_compra="1329999" nombre_pliego="pedido_1329999.doc" objeto="Compra cola gobernada" />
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


class QueueDownloader:
    def __init__(self) -> None:
        self.download_calls: list[str] = []

    def download(self, source_url: str) -> DownloadedDocument:
        self.download_calls.append(source_url)
        return DownloadedDocument(
            source_url=source_url,
            mime_type="application/msword",
            body=f"queue:{source_url}".encode("utf-8"),
            downloaded_at=datetime(2026, 4, 11, 12, 0, tzinfo=UTC),
        )


def build_session_manager() -> StubSessionManager:
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    return StubSessionManager(session_factory)


def build_client(session_manager: StubSessionManager, downloader: QueueDownloader | None = None) -> TestClient:
    app = create_app()
    app.dependency_overrides[discovery_dependencies.get_discovery_governance_service] = lambda: DiscoveryGovernanceService(session_manager)
    app.dependency_overrides[discovery_dependencies.get_download_queue_execution_service] = (
        lambda: DownloadQueueExecutionService(session_manager, downloader=downloader or QueueDownloader())
    )
    return TestClient(app)


def seed_governed_document(session_manager: StubSessionManager) -> DownloadDecision:
    with session_manager.session() as session:
        source_system = SourceSystem(code="arce_current_calls", name="ARCE current calls", base_url="https://example.test", active=True)
        source_snapshot = SourceSnapshot(
            source_system=source_system,
            fetched_at=datetime(2026, 4, 11, 10, 0, tzinfo=UTC),
            content_sha256="a" * 64,
            payload_text="<reporte />",
            payload_bytes=10,
            metadata_json={},
        )
        tender = Tender(
            external_id="arce-current-calls:1329999",
            title="Compra cola gobernada",
            status="active",
            source_record_id="1329999",
            source_system=source_system,
            published_at=datetime(2026, 4, 11, 10, 0, tzinfo=UTC),
        )
        raw_record = RawRecord(
            source_system=source_system,
            source_snapshot=source_snapshot,
            record_type="tender",
            external_id=tender.external_id,
            content_sha256="b" * 64,
            payload_text=RAW_TENDER_XML,
            metadata_json={},
        )
        session.add_all([source_system, source_snapshot, tender, raw_record])
        session.commit()

    discovery = DiscoveryGovernanceService(session_manager)
    governed = discovery.ensure_procurement_document_governance(
        tender_external_id="arce-current-calls:1329999",
        source_record_id="1329999",
        document_type="pliego",
        file_name="pedido_1329999.doc",
        source_url="https://www.comprasestatales.gub.uy/Pliegos/pedido_1329999.doc",
        storage_path="arce_current_calls/1329999/pliego/pedido_1329999.doc",
        probe_content_type="application/msword",
        probe_size_bytes=64 * 1024,
        probe_etag="etag:1329999",
        probe_last_modified="Fri, 11 Apr 2026 12:00:00 GMT",
        probe_status="completed",
    )
    with session_manager.session() as session:
        decision = session.scalar(select(DownloadDecision).where(DownloadDecision.resource_id == uuid.UUID(governed.resource_id)))
        assert decision is not None
        return decision


def test_download_queue_claim_and_execute_transitions_pending_to_running_to_completed() -> None:
    session_manager = build_session_manager()
    decision = seed_governed_document(session_manager)
    discovery = DiscoveryGovernanceService(session_manager)
    downloader = QueueDownloader()
    executor = DownloadQueueExecutionService(session_manager, downloader=downloader, worker_name="queue-test")

    with session_manager.session() as session:
        stored = session.scalar(select(DownloadDecision).where(DownloadDecision.id == decision.id))
        assert stored is not None
        assert stored.queue_status == "pending"

    claimed = discovery.claim_download_queue(worker_name="queue-test", limit=1)
    assert len(claimed) == 1

    with session_manager.session() as session:
        running_decision = session.scalar(select(DownloadDecision).where(DownloadDecision.id == decision.id))
        running_run = session.scalar(select(DownloadRun).where(DownloadRun.id == claimed[0].id))
        assert running_decision is not None
        assert running_run is not None
        assert running_decision.queue_status == "running"
        assert running_run.status == "running"

    terminal = executor._execute_claimed_run(str(claimed[0].id))

    assert terminal == "completed"
    assert len(downloader.download_calls) == 1

    with session_manager.session() as session:
        completed_decision = session.scalar(select(DownloadDecision).where(DownloadDecision.id == decision.id))
        completed_run = session.scalar(select(DownloadRun).where(DownloadRun.id == claimed[0].id))
        documents = session.scalars(select(Document)).all()

    assert completed_decision is not None
    assert completed_decision.queue_status == "completed"
    assert completed_decision.last_run_status == "completed"
    assert completed_run is not None
    assert completed_run.status == "completed"
    assert completed_run.result_status == "downloaded"
    assert len(documents) == 1


def test_download_queue_worker_is_idempotent_until_explicit_retry() -> None:
    session_manager = build_session_manager()
    decision = seed_governed_document(session_manager)
    downloader = QueueDownloader()
    executor = DownloadQueueExecutionService(session_manager, downloader=downloader, worker_name="queue-test")

    first = executor.run(limit=5)
    second = executor.run(limit=5)

    assert first.claimed == 1
    assert first.completed == 1
    assert second.claimed == 0
    assert len(downloader.download_calls) == 1

    discovery = DiscoveryGovernanceService(session_manager)
    retried = discovery.retry_download_decision(str(decision.id))
    assert retried.queue_status == "pending"

    third = executor.run(limit=5)
    assert third.claimed == 1
    assert third.completed == 1
    assert len(downloader.download_calls) == 2

    with session_manager.session() as session:
        runs = session.scalars(select(DownloadRun).order_by(DownloadRun.started_at.asc())).all()

    assert len(runs) == 2
    assert runs[0].result_status == "downloaded"
    assert runs[1].result_status == "unchanged"


def test_download_queue_api_exposes_queue_runs_and_execution() -> None:
    session_manager = build_session_manager()
    decision = seed_governed_document(session_manager)
    downloader = QueueDownloader()
    client = build_client(session_manager, downloader=downloader)

    queue = client.get("/api/v1/downloads/queue")
    assert queue.status_code == 200
    queue_payload = queue.json()
    assert queue_payload["items"][0]["decision_id"] == str(decision.id)
    assert queue_payload["items"][0]["queue_status"] == "pending"

    executed = client.post("/api/v1/downloads/queue/execute?limit=5&worker_name=test-api-queue")
    assert executed.status_code == 200
    executed_payload = executed.json()
    assert executed_payload["status"] == "ok"
    assert executed_payload["claimed"] == 1
    assert executed_payload["completed"] == 1

    runs = client.get("/api/v1/downloads/runs?limit=10")
    assert runs.status_code == 200
    runs_payload = runs.json()
    assert runs_payload["items"][0]["status"] == "completed"
    assert runs_payload["items"][0]["result_status"] == "downloaded"

    retried = client.post(f"/api/v1/downloads/{decision.id}/retry")
    assert retried.status_code == 200
    assert retried.json()["queue_status"] == "pending"

    overridden = client.post(f"/api/v1/downloads/{decision.id}/override?decision=hold_metadata&reason=manual_hold")
    assert overridden.status_code == 200
    assert overridden.json()["decision"] == "hold_metadata"
    assert overridden.json()["queue_status"] == "blocked"
