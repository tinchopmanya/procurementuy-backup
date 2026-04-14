from __future__ import annotations

from contextlib import contextmanager

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.dependencies import discovery as discovery_dependencies
from app.main import create_app
from app.services.discovery import DiscoveryGovernanceService
from procurement_db.base import Base
from procurement_db.models import DatasetResource
from worker.download_queue import DownloadQueueExecutionService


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


def build_client(session_manager: StubSessionManager) -> TestClient:
    app = create_app()
    app.dependency_overrides[discovery_dependencies.get_discovery_governance_service] = lambda: DiscoveryGovernanceService(session_manager)
    app.dependency_overrides[discovery_dependencies.get_download_queue_execution_service] = lambda: DownloadQueueExecutionService(session_manager)
    return TestClient(app)


def seed_discovery_fixture(session_manager: StubSessionManager) -> None:
    service = DiscoveryGovernanceService(session_manager)
    service.discover_resources()
    with session_manager.session() as session:
        current_calls = session.scalar(select(DatasetResource).where(DatasetResource.resource_key == "uy.procurement.arce.current_calls.report"))
        assert current_calls is not None
        current_calls.probe_status = "completed"
        current_calls.availability_status = "reachable"
        current_calls.content_type = "application/xml"
        current_calls.size_bytes = 1024 * 1024 * 2

        bcu_series = session.scalar(select(DatasetResource).where(DatasetResource.resource_key == "uy.finance.bcu.series.portal"))
        assert bcu_series is not None
        bcu_series.probe_status = "completed"
        bcu_series.availability_status = "reachable"
        bcu_series.format_hint = "7z"
        bcu_series.size_bytes = 1024 * 1024 * 320

        rupe = session.scalar(select(DatasetResource).where(DatasetResource.resource_key == "uy.procurement.rupe.suppliers.portal"))
        assert rupe is not None
        rupe.probe_status = "completed"
        rupe.availability_status = "reachable"
        rupe.content_type = "text/html"
        rupe.size_bytes = 1024 * 1024 * 3
        session.commit()

    service.score_resources()
    service.decide_downloads()


def test_discovery_catalog_and_governance_endpoints() -> None:
    session_manager = build_session_manager()
    seed_discovery_fixture(session_manager)
    client = build_client(session_manager)

    catalog = client.get("/api/v1/discovery/catalog")
    assert catalog.status_code == 200
    catalog_payload = catalog.json()
    assert any(item["dataset_key"] == "uy.procurement.arce.current_calls" for item in catalog_payload["items"])

    queue = client.get("/api/v1/downloads/queue")
    assert queue.status_code == 200
    queue_payload = queue.json()
    assert any(item["decision"] == "download_now" for item in queue_payload["items"])
    assert any(item["decision"] == "sample_only" for item in queue_payload["items"])
    assert all("queue_status" in item for item in queue_payload["items"])

    rejected = client.get("/api/v1/downloads/rejected")
    assert rejected.status_code == 200
    rejected_payload = rejected.json()
    assert any(item["decision"] == "hold_metadata" for item in rejected_payload["items"])

    history = client.get("/api/v1/downloads/history")
    assert history.status_code == 200
    assert isinstance(history.json()["items"], list)

    runs = client.get("/api/v1/downloads/runs")
    assert runs.status_code == 200
    assert isinstance(runs.json()["items"], list)

    sources = client.get("/api/v1/ingestion/sources")
    assert sources.status_code == 200
    assert any(item["code"] == "arce_current_calls" for item in sources.json()["items"])


def test_discovery_recalculate_endpoint_runs_end_to_end() -> None:
    session_manager = build_session_manager()
    client = build_client(session_manager)

    response = client.post("/api/v1/discovery/score/recalculate")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["resources_seen"] >= 7
    assert payload["resources_changed"] >= payload["resources_seen"]


def test_procurement_document_governance_marks_targeting_flags() -> None:
    session_manager = build_session_manager()
    service = DiscoveryGovernanceService(session_manager)
    client = build_client(session_manager)

    service.ensure_procurement_document_governance(
        tender_external_id="arce-current-calls:targeting-1",
        source_record_id="targeting-1",
        document_type="anexo",
        file_name="adjunto_1.zip",
        source_title="Resolucion de adjudicacion ACME",
        source_label="Resolucion de adjudicacion ACME",
        source_link_text="Resolucion de adjudicacion ACME",
        source_link_context="xml:aclaraciones_adj/aclaracion/@texto",
        source_url="https://example.test/adjunto_1.zip",
        storage_path="docs/adjunto_1.zip",
        probe_content_type="application/zip",
        probe_size_bytes=2048,
    )
    service.ensure_procurement_document_governance(
        tender_external_id="arce-current-calls:targeting-2",
        source_record_id="targeting-2",
        document_type="anexo",
        file_name="resolucion_prorroga.pdf",
        source_title="Resolucion de prorroga",
        source_label="Resolucion de prorroga",
        source_link_text="Resolucion de prorroga",
        source_link_context="xml:aclaraciones_adj/aclaracion/@texto",
        source_url="https://example.test/resolucion_prorroga.pdf",
        storage_path="docs/resolucion_prorroga.pdf",
        probe_content_type="application/pdf",
        probe_size_bytes=1536,
    )
    service.ensure_procurement_document_governance(
        tender_external_id="arce-current-calls:targeting-3",
        source_record_id="targeting-3",
        document_type="pliego",
        file_name="pliego_general.pdf",
        source_url="https://example.test/pliego_general.pdf",
        storage_path="docs/pliego_general.pdf",
        probe_content_type="application/pdf",
        probe_size_bytes=1024,
    )

    queue = client.get("/api/v1/downloads/queue")
    assert queue.status_code == 200
    items = queue.json()["items"]
    adjudication_item = next(item for item in items if item["resource_name"] == "adjunto_1.zip")
    prorroga_item = next(item for item in items if item["resource_name"] == "resolucion_prorroga.pdf")
    low_value_item = next(item for item in items if item["resource_name"] == "pliego_general.pdf")

    assert adjudication_item["adjudication_candidate"] is True
    assert adjudication_item["supplier_evidence_candidate"] is True
    assert adjudication_item["resolution_classification"] == "real_adjudication"
    assert adjudication_item["source_title"] == "Resolucion de adjudicacion ACME"
    assert adjudication_item["source_label"] == "Resolucion de adjudicacion ACME"
    assert "adjudicacion" in (adjudication_item["adjudication_hint"] or "")
    assert adjudication_item["low_value_document"] is False

    assert prorroga_item["adjudication_candidate"] is False
    assert prorroga_item["resolution_classification"] == "prorroga_ampliacion_modificacion"
    assert "prorroga" in (prorroga_item["resolution_reason"] or "")

    assert low_value_item["adjudication_candidate"] is False
    assert low_value_item["low_value_document"] is True
    assert low_value_item["resolution_classification"] == "generic_formulario"
    assert "pliego" in (low_value_item["low_value_reason"] or "")
