from __future__ import annotations

from contextlib import contextmanager
from datetime import UTC, datetime
from urllib.error import URLError

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.dependencies import tender as tender_dependencies
from app.main import create_app
from app.services.tender import TenderQueryService
from procurement_db.base import Base
from procurement_db.models import DatasetResource, Document, DownloadDecision, DownloadRun, IngestionRun, RawRecord, SourceSnapshot, SourceSystem, Tender
from worker.tender_documents import DownloadedDocument, FetchTenderDocumentsService, HttpDocumentDownloader, ProbedDocument, detect_arce_tender_documents


RAW_TENDER_XML = """
<compra id_compra="1326663" nombre_pliego="pedido_1326663.doc" objeto="Compra con pliego">
  <aclaraciones_lla>
    <aclaracion texto="Aclaracion 1" fecha="19/03/2026 15:13" nom_archivo="aclar_llamado_1326663_0.xls" />
    <aclaracion texto="Aclaracion 2" fecha="20/03/2026 15:13" nom_archivo="aclar_llamado_1326663_1.pdf" />
  </aclaraciones_lla>
</compra>
""".strip()


RAW_TENDER_XML_WITH_GOVERNANCE = """
<compra id_compra="1327777" nombre_pliego="pedido_1327777.doc" objeto="Compra con governance">
  <aclaraciones_lla>
    <aclaracion texto="Paquete pesado" fecha="19/03/2026 15:13" nom_archivo="paquete_1327777.zip" />
    <aclaracion texto="Ficha html" fecha="20/03/2026 15:13" nom_archivo="ficha_1327777.html" />
  </aclaraciones_lla>
</compra>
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


class StubDocumentDownloader:
    def __init__(self) -> None:
        self.probe_calls: list[str] = []
        self.download_calls: list[str] = []

    def probe(self, source_url: str) -> ProbedDocument:
        self.probe_calls.append(source_url)
        file_name = source_url.rsplit("/", 1)[-1]
        return ProbedDocument(
            source_url=source_url,
            mime_type="application/pdf" if file_name.lower().endswith(".pdf") else "application/octet-stream",
            size_bytes=2048,
            etag=f"etag:{file_name}",
            last_modified="Fri, 11 Apr 2026 12:00:00 GMT",
            probed_at=datetime(2026, 4, 7, 23, 35, tzinfo=UTC),
        )

    def download(self, source_url: str) -> DownloadedDocument:
        self.download_calls.append(source_url)
        file_name = source_url.rsplit("/", 1)[-1]
        return DownloadedDocument(
            source_url=source_url,
            mime_type="application/pdf" if file_name.lower().endswith(".pdf") else "application/octet-stream",
            body=f"content-for:{file_name}".encode("utf-8"),
            downloaded_at=datetime(2026, 4, 7, 23, 40, tzinfo=UTC),
        )


class FailOnMatchingDocumentDownloader(StubDocumentDownloader):
    def __init__(self, needle: str, exc: Exception) -> None:
        super().__init__()
        self._needle = needle
        self._exc = exc

    def download(self, source_url: str) -> DownloadedDocument:
        if self._needle in source_url:
            raise self._exc
        return super().download(source_url)


class GovernanceDocumentDownloader(StubDocumentDownloader):
    def probe(self, source_url: str) -> ProbedDocument:
        self.probe_calls.append(source_url)
        file_name = source_url.rsplit("/", 1)[-1].lower()
        if file_name.endswith(".zip"):
            mime_type = "application/zip"
            size_bytes = 120 * 1024 * 1024
        elif file_name.endswith(".html"):
            mime_type = "text/html"
            size_bytes = 8 * 1024
        else:
            mime_type = "application/msword"
            size_bytes = 256 * 1024
        return ProbedDocument(
            source_url=source_url,
            mime_type=mime_type,
            size_bytes=size_bytes,
            etag=f"etag:{file_name}",
            last_modified="Fri, 11 Apr 2026 12:00:00 GMT",
            probed_at=datetime(2026, 4, 7, 23, 35, tzinfo=UTC),
        )


class StubHeaders:
    def __init__(self, content_type: str) -> None:
        self._content_type = content_type

    def get_content_type(self) -> str:
        return self._content_type


class StubHttpResponse:
    def __init__(self, chunks: list[bytes], content_type: str = "application/pdf") -> None:
        self._chunks = list(chunks)
        self.headers = StubHeaders(content_type)

    def read(self, size: int = -1) -> bytes:
        return self._chunks.pop(0) if self._chunks else b""


def build_session_manager() -> StubSessionManager:
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    return StubSessionManager(session_factory)


def seed_tender_with_raw_record(session_manager: StubSessionManager, *, raw_xml: str = RAW_TENDER_XML, source_record_id: str = "1326663") -> Tender:
    with session_manager.session() as session:
        source_system = SourceSystem(code="arce_current_calls", name="ARCE current calls", base_url="https://example.test", active=True)
        source_snapshot = SourceSnapshot(
            source_system=source_system,
            fetched_at=datetime(2026, 4, 7, 20, 0, tzinfo=UTC),
            content_sha256="d" * 64,
            payload_text="<reporte />",
            payload_bytes=10,
            metadata_json={},
        )
        tender = Tender(
            external_id=f"arce-current-calls:{source_record_id}",
            title="Compra con pliego",
            status="active",
            source_record_id=source_record_id,
            source_system=source_system,
            published_at=datetime(2026, 4, 7, 20, 0, tzinfo=UTC),
        )
        raw_record = RawRecord(
            source_system=source_system,
            source_snapshot=source_snapshot,
            record_type="tender",
            external_id=tender.external_id,
            content_sha256="abc123",
            payload_text=raw_xml,
            metadata_json={},
        )
        session.add_all([source_system, source_snapshot, tender, raw_record])
        session.commit()
        session.refresh(tender)
        return tender


def test_detect_arce_tender_documents_finds_pliego_and_aclaraciones() -> None:
    candidates = detect_arce_tender_documents(RAW_TENDER_XML, "arce-current-calls:1326663")

    assert len(candidates) == 3
    assert candidates[0].document_type == "pliego"
    assert candidates[0].source_url.endswith("/Pliegos/pedido_1326663.doc")
    assert candidates[1].document_type == "aclaracion_llamado"
    assert candidates[1].source_url.endswith("/Aclaraciones/aclar_llamado_1326663_0.xls")


def test_http_document_downloader_stops_on_wall_clock_timeout() -> None:
    clock_values = iter([0.0, 5.0, 11.5])
    downloader = HttpDocumentDownloader(timeout_seconds=10, chunk_size=4, clock=lambda: next(clock_values))

    try:
        downloader._read_body(StubHttpResponse([b"abcd", b"efgh", b""]))
    except TimeoutError as exc:
        assert "10s wall-clock timeout" in str(exc)
    else:
        raise AssertionError("expected TimeoutError")


def test_fetch_tender_documents_persists_downloaded_documents() -> None:
    session_manager = build_session_manager()
    tender = seed_tender_with_raw_record(session_manager)
    service = FetchTenderDocumentsService(session_manager=session_manager, downloader=StubDocumentDownloader())

    result = service.run(limit=10)

    assert result.tenders_seen == 1
    assert result.documents_detected == 3
    assert result.documents_written == 3

    with session_manager.session() as session:
        documents = session.scalars(select(Document).where(Document.tender_id == tender.id).order_by(Document.file_name)).all()
        run = session.scalar(select(IngestionRun).where(IngestionRun.records_written == 3))

    assert len(documents) == 3
    assert documents[0].storage_path.startswith("arce_current_calls/1326663/")
    assert documents[0].downloaded_at is not None
    assert documents[0].downloaded_at.replace(tzinfo=UTC) == datetime(2026, 4, 7, 23, 40, tzinfo=UTC)
    assert documents[0].content_bytes is not None
    assert run is not None
    assert run.status == "completed"
    assert run.metadata_json["documents_detected"] == 3
    assert run.metadata_json["documents_written"] == 3
    assert run.metadata_json["documents_downloaded"] == 3
    assert run.metadata_json["documents_unchanged"] == 0
    assert run.metadata_json["documents_failed"] == 0
    assert run.metadata_json["bytes_downloaded"] > 0
    assert run.metadata_json["mb_downloaded"] >= 0
    assert run.metadata_json["current_document_url"] is None


def test_fetch_tender_documents_continues_after_document_timeout() -> None:
    session_manager = build_session_manager()
    tender = seed_tender_with_raw_record(session_manager)
    service = FetchTenderDocumentsService(
        session_manager=session_manager,
        downloader=FailOnMatchingDocumentDownloader("aclar_llamado_1326663_0.xls", TimeoutError("timed out")),
    )

    result = service.run(limit=10)

    assert result.tenders_seen == 1
    assert result.documents_detected == 3
    assert result.documents_written == 2

    with session_manager.session() as session:
        documents = session.scalars(select(Document).where(Document.tender_id == tender.id).order_by(Document.file_name)).all()
        run = session.scalar(select(IngestionRun).order_by(IngestionRun.started_at.desc()))

    assert len(documents) == 2
    assert run is not None
    assert run.status == "completed"
    assert run.records_seen == 1
    assert run.records_written == 2
    assert run.metadata_json["documents_failed"] == 1
    assert run.metadata_json["documents_timeout"] == 1
    assert run.metadata_json["documents_written"] == 2
    assert run.metadata_json["bytes_downloaded"] > 0
    assert run.metadata_json["failed_documents"][0]["tender_external_id"] == tender.external_id
    assert "aclar_llamado_1326663_0.xls" in run.metadata_json["failed_documents"][0]["source_url"]
    assert run.metadata_json["failed_documents"][0]["error_type"] == "TimeoutError"


def test_fetch_tender_documents_continues_after_document_download_error() -> None:
    session_manager = build_session_manager()
    tender = seed_tender_with_raw_record(session_manager)
    service = FetchTenderDocumentsService(
        session_manager=session_manager,
        downloader=FailOnMatchingDocumentDownloader("pedido_1326663.doc", URLError("dns failed")),
    )

    result = service.run(limit=10)

    assert result.tenders_seen == 1
    assert result.documents_detected == 3
    assert result.documents_written == 2

    with session_manager.session() as session:
        documents = session.scalars(select(Document).where(Document.tender_id == tender.id).order_by(Document.file_name)).all()
        run = session.scalar(select(IngestionRun).order_by(IngestionRun.started_at.desc()))

    assert len(documents) == 2
    assert documents[0].file_name != "pedido_1326663.doc"
    assert run is not None
    assert run.status == "completed"
    assert run.metadata_json["documents_failed"] == 1
    assert run.metadata_json["failed_documents"][0]["error_type"] == "URLError"
    assert "dns failed" in run.metadata_json["failed_documents"][0]["error"]


def test_fetch_tender_documents_is_idempotent_for_unchanged_documents() -> None:
    session_manager = build_session_manager()
    tender = seed_tender_with_raw_record(session_manager)
    service = FetchTenderDocumentsService(session_manager=session_manager, downloader=StubDocumentDownloader())

    first_result = service.run(limit=10)
    second_result = service.run(limit=10)

    assert first_result.documents_written == 3
    assert second_result.documents_detected == 3
    assert second_result.documents_written == 0

    with session_manager.session() as session:
        documents = session.scalars(select(Document).where(Document.tender_id == tender.id)).all()
        latest_run = session.scalar(select(IngestionRun).order_by(IngestionRun.started_at.desc()))

    assert len(documents) == 3
    assert latest_run is not None
    assert latest_run.status == "completed"
    assert latest_run.metadata_json["documents_skipped"] == 3
    assert latest_run.metadata_json["documents_unchanged"] == 3
    assert latest_run.metadata_json["documents_deduplicated"] == 0
    assert latest_run.records_written == 0


def test_fetch_tender_documents_respects_governance_policy_states() -> None:
    session_manager = build_session_manager()
    tender = seed_tender_with_raw_record(
        session_manager,
        raw_xml=RAW_TENDER_XML_WITH_GOVERNANCE,
        source_record_id="1327777",
    )
    downloader = GovernanceDocumentDownloader()
    service = FetchTenderDocumentsService(session_manager=session_manager, downloader=downloader)

    result = service.run(limit=10)

    assert result.tenders_seen == 1
    assert result.documents_detected == 3
    assert result.documents_written == 1
    assert len(downloader.download_calls) == 1
    assert downloader.download_calls[0].endswith("pedido_1327777.doc")

    with session_manager.session() as session:
        documents = session.scalars(select(Document).where(Document.tender_id == tender.id).order_by(Document.file_name)).all()
        run = session.scalar(select(IngestionRun).order_by(IngestionRun.started_at.desc()))
        resources = session.scalars(select(DatasetResource).order_by(DatasetResource.resource_key)).all()
        decisions = session.scalars(select(DownloadDecision).order_by(DownloadDecision.decided_at.asc())).all()
        download_runs = session.scalars(select(DownloadRun).order_by(DownloadRun.started_at.asc())).all()

    assert len(documents) == 1
    assert documents[0].file_name == "pedido_1327777.doc"
    assert run is not None
    assert run.metadata_json["documents_downloaded"] == 1
    assert run.metadata_json["documents_deferred_large_file"] == 1
    assert run.metadata_json["documents_blocked_by_policy"] == 1
    assert run.metadata_json["documents_sample_only"] == 0
    assert any(item["status"] == "downloaded" for item in run.metadata_json["document_events"])
    assert any(item["status"] == "deferred_large_file" for item in run.metadata_json["document_events"])
    assert any(item["status"] == "blocked_by_policy" for item in run.metadata_json["document_events"])

    assert len(resources) == 3
    resource_key_by_id = {str(resource.id): resource.resource_key for resource in resources}
    decision_map = {resource_key_by_id[str(decision.resource_id)]: decision.decision for decision in decisions}
    assert decision_map["uy.procurement.arce.documents::1327777::pedido_1327777.doc"] == "download_now"
    assert decision_map["uy.procurement.arce.documents::1327777::paquete_1327777.zip"] == "priorizable_large"
    assert decision_map["uy.procurement.arce.documents::1327777::ficha_1327777.html"] == "hold_metadata"

    statuses = [item.status for item in download_runs]
    result_statuses = [item.result_status for item in download_runs]
    assert statuses.count("completed") == 1
    assert statuses.count("deferred") == 1
    assert statuses.count("blocked") == 1
    assert result_statuses.count("downloaded") == 1
    assert result_statuses.count("deferred_large_file") == 1
    assert result_statuses.count("blocked_by_policy") == 1


def test_list_tender_documents_endpoint() -> None:
    session_manager = build_session_manager()
    tender = seed_tender_with_raw_record(session_manager)

    with session_manager.session() as session:
        session.add(
            Document(
                tender_id=tender.id,
                document_type="pliego",
                file_name="pedido_1326663.doc",
                title="Pliego principal",
                source_url="https://www.comprasestatales.gub.uy/Pliegos/pedido_1326663.doc",
                storage_path="arce_current_calls/1326663/pliego/pedido_1326663.doc",
                sha256="f" * 64,
                mime_type="application/msword",
                downloaded_at=datetime(2026, 4, 7, 23, 40, tzinfo=UTC),
                content_bytes=b"doc-bytes",
            )
        )
        session.commit()

    app = create_app()
    app.dependency_overrides[tender_dependencies.get_tender_query_service] = lambda: TenderQueryService(session_manager)
    client = TestClient(app)

    response = client.get(f"/api/v1/tenders/{tender.external_id}/documents")

    assert response.status_code == 200
    payload = response.json()
    assert len(payload["items"]) == 1
    assert payload["items"][0]["file_name"] == "pedido_1326663.doc"
    assert payload["items"][0]["document_type"] == "pliego"


def test_list_tender_documents_endpoint_returns_404_for_missing_tender() -> None:
    session_manager = build_session_manager()
    app = create_app()
    app.dependency_overrides[tender_dependencies.get_tender_query_service] = lambda: TenderQueryService(session_manager)
    client = TestClient(app)

    response = client.get("/api/v1/tenders/arce-current-calls:missing/documents")

    assert response.status_code == 404
