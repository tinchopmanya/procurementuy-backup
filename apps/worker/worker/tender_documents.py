from __future__ import annotations

import hashlib
import logging
import mimetypes
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Protocol
from urllib.parse import quote
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.services.discovery import DiscoveryGovernanceService
from procurement_db.models import Document, IngestionRun, RawRecord, SourceSystem, Tender


ARCE_PLIEGOS_BASE_URL = "https://www.comprasestatales.gub.uy/Pliegos"
ARCE_ACLARACIONES_BASE_URL = "https://www.comprasestatales.gub.uy/Aclaraciones"
ARCE_DOCUMENT_FETCH_SOURCE_CODE = "arce_tender_documents"
ARCE_DOCUMENT_FETCH_SOURCE_NAME = "ARCE tender documents"
ARCE_DOCUMENT_REQUEST_TIMEOUT_SECONDS = 20
PROGRESS_LOG_EVERY_TENDERS = 10
PROGRESS_LOG_EVERY_DOCUMENTS = 25

logger = logging.getLogger("worker.tender_documents")


@dataclass(slots=True)
class TenderDocumentCandidate:
    tender_external_id: str
    source_record_id: str
    document_type: str
    file_name: str
    title: str | None
    source_label: str | None
    source_link_text: str | None
    source_link_context: str | None
    source_url: str
    storage_path: str


@dataclass(slots=True)
class DownloadedDocument:
    source_url: str
    mime_type: str | None
    body: bytes
    downloaded_at: datetime


@dataclass(slots=True)
class ProbedDocument:
    source_url: str
    mime_type: str | None
    size_bytes: int | None
    etag: str | None
    last_modified: str | None
    probed_at: datetime


@dataclass(slots=True)
class FetchTenderDocumentsResult:
    ingestion_run_id: str
    tenders_seen: int
    documents_detected: int
    documents_written: int


class DocumentDownloader(Protocol):
    def probe(self, source_url: str) -> ProbedDocument: ...

    def download(self, source_url: str) -> DownloadedDocument: ...


class HttpDocumentDownloader:
    def __init__(
        self,
        user_agent: str = "procurementuy/0.1",
        timeout_seconds: int = ARCE_DOCUMENT_REQUEST_TIMEOUT_SECONDS,
        chunk_size: int = 64 * 1024,
        clock=time.monotonic,
    ) -> None:
        self._user_agent = user_agent
        self._timeout_seconds = timeout_seconds
        self._chunk_size = chunk_size
        self._clock = clock

    def probe(self, source_url: str) -> ProbedDocument:
        request = Request(source_url, headers={"User-Agent": self._user_agent}, method="HEAD")
        try:
            with urlopen(request, timeout=self._timeout_seconds) as response:
                size_header = response.headers.get("Content-Length")
                return ProbedDocument(
                    source_url=source_url,
                    mime_type=response.headers.get_content_type(),
                    size_bytes=int(size_header) if size_header and size_header.isdigit() else None,
                    etag=response.headers.get("ETag"),
                    last_modified=response.headers.get("Last-Modified"),
                    probed_at=datetime.now(UTC),
                )
        except Exception:
            request = Request(source_url, headers={"User-Agent": self._user_agent})
            with urlopen(request, timeout=self._timeout_seconds) as response:
                size_header = response.headers.get("Content-Length")
                return ProbedDocument(
                    source_url=source_url,
                    mime_type=response.headers.get_content_type(),
                    size_bytes=int(size_header) if size_header and size_header.isdigit() else None,
                    etag=response.headers.get("ETag"),
                    last_modified=response.headers.get("Last-Modified"),
                    probed_at=datetime.now(UTC),
                )

    def download(self, source_url: str) -> DownloadedDocument:
        request = Request(source_url, headers={"User-Agent": self._user_agent})
        with urlopen(request, timeout=self._timeout_seconds) as response:
            return DownloadedDocument(
                source_url=source_url,
                mime_type=response.headers.get_content_type(),
                body=self._read_body(response),
                downloaded_at=datetime.now(UTC),
            )

    def _read_body(self, response) -> bytes:
        started_at = self._clock()
        chunks: list[bytes] = []
        while True:
            if self._clock() - started_at > self._timeout_seconds:
                raise TimeoutError(f"document download exceeded {self._timeout_seconds}s wall-clock timeout")
            chunk = response.read(self._chunk_size)
            if not chunk:
                break
            chunks.append(chunk)
        return b"".join(chunks)


def build_arce_document_url(document_type: str, file_name: str) -> str:
    base_url = ARCE_PLIEGOS_BASE_URL if document_type == "pliego" else ARCE_ACLARACIONES_BASE_URL
    return f"{base_url}/{quote(file_name)}"


def detect_arce_tender_documents(raw_xml: str, tender_external_id: str) -> list[TenderDocumentCandidate]:
    compra = ET.fromstring(raw_xml)
    source_record_id = compra.attrib.get("id_compra", "unknown")

    candidates: list[TenderDocumentCandidate] = []
    nombre_pliego = compra.attrib.get("nombre_pliego")
    if nombre_pliego:
        candidates.append(
            TenderDocumentCandidate(
                tender_external_id=tender_external_id,
                source_record_id=source_record_id,
                document_type="pliego",
                file_name=nombre_pliego,
                title="Pliego principal",
                source_label="Pliego principal",
                source_link_text=nombre_pliego,
                source_link_context="xml:compra/nombre_pliego",
                source_url=build_arce_document_url("pliego", nombre_pliego),
                storage_path=f"arce_current_calls/{source_record_id}/pliego/{nombre_pliego}",
            )
        )

    for container_tag, document_type in (("aclaraciones_lla", "aclaracion_llamado"), ("aclaraciones_adj", "aclaracion_adjudicacion")):
        for aclaracion in compra.findall(f"./{container_tag}/aclaracion"):
            file_name = aclaracion.attrib.get("nom_archivo")
            if not file_name:
                continue
            candidates.append(
                TenderDocumentCandidate(
                    tender_external_id=tender_external_id,
                    source_record_id=source_record_id,
                    document_type=document_type,
                    file_name=file_name,
                    title=aclaracion.attrib.get("texto"),
                    source_label=aclaracion.attrib.get("texto") or file_name,
                    source_link_text=aclaracion.attrib.get("texto") or file_name,
                    source_link_context=f"xml:{container_tag}/aclaracion/@texto",
                    source_url=build_arce_document_url(document_type, file_name),
                    storage_path=f"arce_current_calls/{source_record_id}/aclaraciones/{file_name}",
                )
            )

    return candidates


def guess_mime_type(file_name: str, reported_mime_type: str | None) -> str | None:
    if reported_mime_type and reported_mime_type != "application/octet-stream":
        return reported_mime_type
    guessed, _ = mimetypes.guess_type(file_name)
    return guessed


def mb_from_bytes(total_bytes: int) -> float:
    return float((Decimal(total_bytes) / Decimal(1024 * 1024)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _candidate_metadata(candidate: TenderDocumentCandidate) -> dict:
    return {
        "source_title": candidate.title,
        "source_label": candidate.source_label,
        "source_link_text": candidate.source_link_text,
        "source_link_context": candidate.source_link_context,
    }


class FetchTenderDocumentsService:
    def __init__(self, session_manager, downloader: DocumentDownloader | None = None) -> None:
        self._session_manager = session_manager
        self._downloader = downloader or HttpDocumentDownloader()
        self._discovery_service = DiscoveryGovernanceService(session_manager)

    def run(self, limit: int | None = None) -> FetchTenderDocumentsResult:
        with self._session_manager.session() as session:
            source_system = self._ensure_source_system(session)
            run = IngestionRun(
                source_system_id=source_system.id,
                status="running",
                started_at=datetime.now(UTC),
                metadata_json={"source_code": source_system.code},
            )
            session.add(run)
            session.commit()

            try:
                tender_query = select(Tender).where(Tender.source_record_id.is_not(None)).order_by(Tender.published_at.desc(), Tender.created_at.desc())
                if limit is not None:
                    tender_query = tender_query.limit(limit)
                tenders = session.scalars(tender_query).all()

                documents_detected = 0
                documents_written = 0
                documents_failed = 0
                documents_skipped = 0
                documents_deduplicated = 0
                documents_downloaded = 0
                documents_unchanged = 0
                documents_timeout = 0
                documents_deferred_large_file = 0
                documents_blocked_by_policy = 0
                documents_sample_only = 0
                bytes_downloaded = 0
                failed_documents: list[dict[str, str]] = []
                document_events: list[dict[str, str | int | float | None]] = []

                for tender_index, tender in enumerate(tenders, start=1):
                    logger.info(
                        "Processing tender %s/%s external_id=%s source_record_id=%s",
                        tender_index,
                        len(tenders),
                        tender.external_id,
                        tender.source_record_id,
                    )
                    raw_record = session.scalar(
                        select(RawRecord)
                        .where(RawRecord.external_id == tender.external_id, RawRecord.record_type == "tender")
                        .order_by(RawRecord.created_at.desc())
                    )
                    if raw_record is None:
                        logger.warning("Skipping tender external_id=%s because no raw record was found", tender.external_id)
                        run.records_seen = tender_index
                        session.commit()
                        continue

                    candidates = detect_arce_tender_documents(raw_record.payload_text, tender.external_id)
                    documents_detected += len(candidates)
                    if not candidates:
                        logger.info("Tender external_id=%s has no document candidates", tender.external_id)

                    for candidate_index, candidate in enumerate(candidates, start=1):
                        run.metadata_json = self._build_run_metadata(
                            run=run,
                            documents_detected=documents_detected,
                            documents_written=documents_written,
                            documents_failed=documents_failed,
                            documents_skipped=documents_skipped,
                            documents_deduplicated=documents_deduplicated,
                            bytes_downloaded=bytes_downloaded,
                            failed_documents=failed_documents,
                            current_tender_external_id=tender.external_id,
                            current_document_url=candidate.source_url,
                            documents_downloaded=documents_downloaded,
                            documents_unchanged=documents_unchanged,
                            documents_timeout=documents_timeout,
                            documents_deferred_large_file=documents_deferred_large_file,
                            documents_blocked_by_policy=documents_blocked_by_policy,
                            documents_sample_only=documents_sample_only,
                            document_events=document_events,
                        )
                        session.commit()
                        logger.info(
                            "Downloading document tender=%s document=%s/%s url=%s",
                            tender.external_id,
                            candidate_index,
                            len(candidates),
                            candidate.source_url,
                        )
                        try:
                            probe = self._downloader.probe(candidate.source_url)
                            governance = self._discovery_service.ensure_procurement_document_governance(
                                tender_external_id=tender.external_id,
                                source_record_id=candidate.source_record_id,
                                document_type=candidate.document_type,
                                file_name=candidate.file_name,
                                source_title=candidate.title,
                                source_label=candidate.source_label,
                                source_link_text=candidate.source_link_text,
                                source_link_context=candidate.source_link_context,
                                source_url=candidate.source_url,
                                storage_path=candidate.storage_path,
                                probe_content_type=probe.mime_type,
                                probe_size_bytes=probe.size_bytes,
                                probe_etag=probe.etag,
                                probe_last_modified=probe.last_modified,
                                probe_status="completed",
                                probe_error=None,
                            )
                        except Exception as probe_exc:
                            governance = self._discovery_service.ensure_procurement_document_governance(
                                tender_external_id=tender.external_id,
                                source_record_id=candidate.source_record_id,
                                document_type=candidate.document_type,
                                file_name=candidate.file_name,
                                source_title=candidate.title,
                                source_label=candidate.source_label,
                                source_link_text=candidate.source_link_text,
                                source_link_context=candidate.source_link_context,
                                source_url=candidate.source_url,
                                storage_path=candidate.storage_path,
                                probe_status="failed",
                                probe_error=str(probe_exc),
                            )
                            probe = ProbedDocument(
                                source_url=candidate.source_url,
                                mime_type=None,
                                size_bytes=None,
                                etag=None,
                                last_modified=None,
                                probed_at=datetime.now(UTC),
                            )

                        if governance.decision == "priorizable_large":
                            documents_deferred_large_file += 1
                            self._append_document_event(
                                events=document_events,
                                status="deferred_large_file",
                                tender_external_id=tender.external_id,
                                source_url=candidate.source_url,
                                file_name=candidate.file_name,
                                detail=governance.decision_reason,
                                decision=governance.decision,
                                size_bytes=probe.size_bytes,
                            )
                            self._record_download_execution(
                                resource_id=governance.resource_id,
                                status="deferred_large_file",
                                decision_snapshot=governance.decision,
                                bytes_downloaded=0,
                                error_summary=None,
                                tender_external_id=tender.external_id,
                                source_url=candidate.source_url,
                                file_name=candidate.file_name,
                                ingestion_run_id=str(run.id),
                            )
                            run.records_seen = tender_index
                            run.metadata_json = self._build_run_metadata(
                                run=run,
                                documents_detected=documents_detected,
                                documents_written=documents_written,
                                documents_failed=documents_failed,
                                documents_skipped=documents_skipped,
                                documents_deduplicated=documents_deduplicated,
                                bytes_downloaded=bytes_downloaded,
                                failed_documents=failed_documents,
                                current_tender_external_id=tender.external_id,
                                current_document_url=candidate.source_url,
                                documents_downloaded=documents_downloaded,
                                documents_unchanged=documents_unchanged,
                                documents_timeout=documents_timeout,
                                documents_deferred_large_file=documents_deferred_large_file,
                                documents_blocked_by_policy=documents_blocked_by_policy,
                                documents_sample_only=documents_sample_only,
                                document_events=document_events,
                            )
                            session.commit()
                            continue

                        if governance.decision in {"hold_metadata", "skip"}:
                            documents_blocked_by_policy += 1
                            self._append_document_event(
                                events=document_events,
                                status="blocked_by_policy",
                                tender_external_id=tender.external_id,
                                source_url=candidate.source_url,
                                file_name=candidate.file_name,
                                detail=governance.decision_reason,
                                decision=governance.decision,
                                size_bytes=probe.size_bytes,
                            )
                            self._record_download_execution(
                                resource_id=governance.resource_id,
                                status="blocked_by_policy",
                                decision_snapshot=governance.decision,
                                bytes_downloaded=0,
                                error_summary=None,
                                tender_external_id=tender.external_id,
                                source_url=candidate.source_url,
                                file_name=candidate.file_name,
                                ingestion_run_id=str(run.id),
                            )
                            run.records_seen = tender_index
                            run.metadata_json = self._build_run_metadata(
                                run=run,
                                documents_detected=documents_detected,
                                documents_written=documents_written,
                                documents_failed=documents_failed,
                                documents_skipped=documents_skipped,
                                documents_deduplicated=documents_deduplicated,
                                bytes_downloaded=bytes_downloaded,
                                failed_documents=failed_documents,
                                current_tender_external_id=tender.external_id,
                                current_document_url=candidate.source_url,
                                documents_downloaded=documents_downloaded,
                                documents_unchanged=documents_unchanged,
                                documents_timeout=documents_timeout,
                                documents_deferred_large_file=documents_deferred_large_file,
                                documents_blocked_by_policy=documents_blocked_by_policy,
                                documents_sample_only=documents_sample_only,
                                document_events=document_events,
                            )
                            session.commit()
                            continue

                        if governance.decision == "sample_only":
                            documents_sample_only += 1
                            self._append_document_event(
                                events=document_events,
                                status="sample_only",
                                tender_external_id=tender.external_id,
                                source_url=candidate.source_url,
                                file_name=candidate.file_name,
                                detail=governance.decision_reason,
                                decision=governance.decision,
                                size_bytes=probe.size_bytes,
                            )
                            self._record_download_execution(
                                resource_id=governance.resource_id,
                                status="sample_only",
                                decision_snapshot=governance.decision,
                                bytes_downloaded=0,
                                error_summary=None,
                                tender_external_id=tender.external_id,
                                source_url=candidate.source_url,
                                file_name=candidate.file_name,
                                ingestion_run_id=str(run.id),
                            )
                            run.records_seen = tender_index
                            run.metadata_json = self._build_run_metadata(
                                run=run,
                                documents_detected=documents_detected,
                                documents_written=documents_written,
                                documents_failed=documents_failed,
                                documents_skipped=documents_skipped,
                                documents_deduplicated=documents_deduplicated,
                                bytes_downloaded=bytes_downloaded,
                                failed_documents=failed_documents,
                                current_tender_external_id=tender.external_id,
                                current_document_url=candidate.source_url,
                                documents_downloaded=documents_downloaded,
                                documents_unchanged=documents_unchanged,
                                documents_timeout=documents_timeout,
                                documents_deferred_large_file=documents_deferred_large_file,
                                documents_blocked_by_policy=documents_blocked_by_policy,
                                documents_sample_only=documents_sample_only,
                                document_events=document_events,
                            )
                            session.commit()
                            continue

                        try:
                            downloaded = self._downloader.download(candidate.source_url)
                        except Exception as exc:
                            documents_failed += 1
                            if isinstance(exc, TimeoutError):
                                documents_timeout += 1
                            failure = {
                                "tender_external_id": tender.external_id,
                                "source_url": candidate.source_url,
                                "file_name": candidate.file_name,
                                "error_type": type(exc).__name__,
                                "error": str(exc),
                            }
                            failed_documents.append(failure)
                            self._append_document_event(
                                events=document_events,
                                status="timeout" if isinstance(exc, TimeoutError) else "failed",
                                tender_external_id=tender.external_id,
                                source_url=candidate.source_url,
                                file_name=candidate.file_name,
                                detail=str(exc),
                                decision=governance.decision,
                                size_bytes=probe.size_bytes,
                            )
                            self._record_download_execution(
                                resource_id=governance.resource_id,
                                status="timeout" if isinstance(exc, TimeoutError) else "failed",
                                decision_snapshot=governance.decision,
                                bytes_downloaded=0,
                                error_summary=str(exc),
                                tender_external_id=tender.external_id,
                                source_url=candidate.source_url,
                                file_name=candidate.file_name,
                                ingestion_run_id=str(run.id),
                            )
                            logger.warning(
                                "Document download failed tender=%s url=%s error_type=%s error=%s",
                                tender.external_id,
                                candidate.source_url,
                                type(exc).__name__,
                                exc,
                            )
                            run.metadata_json = self._build_run_metadata(
                                run=run,
                                documents_detected=documents_detected,
                                documents_written=documents_written,
                                documents_failed=documents_failed,
                                documents_skipped=documents_skipped,
                                documents_deduplicated=documents_deduplicated,
                                bytes_downloaded=bytes_downloaded,
                                failed_documents=failed_documents,
                                current_tender_external_id=tender.external_id,
                                current_document_url=candidate.source_url,
                                documents_downloaded=documents_downloaded,
                                documents_unchanged=documents_unchanged,
                                documents_timeout=documents_timeout,
                                documents_deferred_large_file=documents_deferred_large_file,
                                documents_blocked_by_policy=documents_blocked_by_policy,
                                documents_sample_only=documents_sample_only,
                                document_events=document_events,
                            )
                            session.commit()
                            continue

                        sha256 = hashlib.sha256(downloaded.body).hexdigest()
                        bytes_downloaded += len(downloaded.body)
                        existing_documents = session.scalars(
                            select(Document)
                            .where(Document.tender_id == tender.id, Document.source_url == candidate.source_url)
                            .order_by(Document.downloaded_at.desc().nullslast(), Document.created_at.desc(), Document.id.desc())
                        )
                        document_list = list(existing_documents)
                        document, duplicates_removed = self._select_canonical_document(document_list)
                        if duplicates_removed:
                            documents_deduplicated += duplicates_removed
                            for duplicate in document_list:
                                if document is not None and duplicate.id != document.id:
                                    session.delete(duplicate)
                            logger.warning(
                                "Document duplicates detected tender=%s url=%s duplicates_removed=%s",
                                tender.external_id,
                                candidate.source_url,
                                duplicates_removed,
                            )
                        mime_type = guess_mime_type(candidate.file_name, downloaded.mime_type)
                        if document is None:
                            document = Document(
                                tender_id=tender.id,
                                document_type=candidate.document_type,
                                file_name=candidate.file_name,
                                title=candidate.title,
                                source_url=candidate.source_url,
                                storage_path=candidate.storage_path,
                                sha256=sha256,
                                metadata_json=_candidate_metadata(candidate),
                            )
                            session.add(document)
                            document.mime_type = mime_type
                            document.downloaded_at = downloaded.downloaded_at
                            document.content_bytes = downloaded.body
                            try:
                                session.flush()
                                documents_written += 1
                                documents_downloaded += 1
                                self._append_document_event(
                                    events=document_events,
                                    status="downloaded",
                                    tender_external_id=tender.external_id,
                                    source_url=candidate.source_url,
                                    file_name=candidate.file_name,
                                    detail=None,
                                    decision=governance.decision,
                                    size_bytes=len(downloaded.body),
                                )
                                self._record_download_execution(
                                    resource_id=governance.resource_id,
                                    status="downloaded",
                                    decision_snapshot=governance.decision,
                                    bytes_downloaded=len(downloaded.body),
                                    error_summary=None,
                                    tender_external_id=tender.external_id,
                                    source_url=candidate.source_url,
                                    file_name=candidate.file_name,
                                    ingestion_run_id=str(run.id),
                                )
                                logger.info(
                                    "Document downloaded tender=%s status=downloaded url=%s sha256=%s bytes=%s",
                                    tender.external_id,
                                    candidate.source_url,
                                    sha256,
                                    len(downloaded.body),
                                )
                            except IntegrityError:
                                session.rollback()
                                document = session.scalar(
                                    select(Document)
                                    .where(Document.tender_id == tender.id, Document.source_url == candidate.source_url)
                                    .order_by(Document.downloaded_at.desc().nullslast(), Document.created_at.desc(), Document.id.desc())
                                )
                                if document is None:
                                    raise
                                logger.warning(
                                    "Document insert raced with existing row tender=%s url=%s document_id=%s",
                                    tender.external_id,
                                    candidate.source_url,
                                    document.id,
                                )
                                unchanged = (
                                    document.document_type == candidate.document_type
                                    and document.file_name == candidate.file_name
                                    and document.title == candidate.title
                                    and document.storage_path == candidate.storage_path
                                    and document.sha256 == sha256
                                    and document.mime_type == mime_type
                                    and document.content_bytes == downloaded.body
                                )
                                if unchanged:
                                    document.metadata_json = _candidate_metadata(candidate)
                                    documents_skipped += 1
                                    documents_unchanged += 1
                                    self._append_document_event(
                                        events=document_events,
                                        status="unchanged",
                                        tender_external_id=tender.external_id,
                                        source_url=candidate.source_url,
                                        file_name=candidate.file_name,
                                        detail="concurrent_duplicate",
                                        decision=governance.decision,
                                        size_bytes=len(downloaded.body),
                                    )
                                    self._record_download_execution(
                                        resource_id=governance.resource_id,
                                        status="unchanged",
                                        decision_snapshot=governance.decision,
                                        bytes_downloaded=0,
                                        error_summary=None,
                                        tender_external_id=tender.external_id,
                                        source_url=candidate.source_url,
                                        file_name=candidate.file_name,
                                        ingestion_run_id=str(run.id),
                                    )
                                    logger.info(
                                        "Document downloaded tender=%s status=skipped url=%s reason=concurrent_duplicate",
                                        tender.external_id,
                                        candidate.source_url,
                                    )
                                else:
                                    document.document_type = candidate.document_type
                                    document.file_name = candidate.file_name
                                    document.title = candidate.title
                                    document.source_url = candidate.source_url
                                    document.storage_path = candidate.storage_path
                                    document.sha256 = sha256
                                    document.metadata_json = _candidate_metadata(candidate)
                                    document.mime_type = mime_type
                                    document.downloaded_at = downloaded.downloaded_at
                                    document.content_bytes = downloaded.body
                                    documents_written += 1
                                    documents_downloaded += 1
                                    self._append_document_event(
                                        events=document_events,
                                        status="downloaded",
                                        tender_external_id=tender.external_id,
                                        source_url=candidate.source_url,
                                        file_name=candidate.file_name,
                                        detail="concurrent_duplicate",
                                        decision=governance.decision,
                                        size_bytes=len(downloaded.body),
                                    )
                                    self._record_download_execution(
                                        resource_id=governance.resource_id,
                                        status="downloaded",
                                        decision_snapshot=governance.decision,
                                        bytes_downloaded=len(downloaded.body),
                                        error_summary=None,
                                        tender_external_id=tender.external_id,
                                        source_url=candidate.source_url,
                                        file_name=candidate.file_name,
                                        ingestion_run_id=str(run.id),
                                    )
                                    logger.info(
                                        "Document downloaded tender=%s status=updated url=%s reason=concurrent_duplicate sha256=%s bytes=%s",
                                        tender.external_id,
                                        candidate.source_url,
                                        sha256,
                                        len(downloaded.body),
                                    )
                        else:
                            unchanged = (
                                document.document_type == candidate.document_type
                                and document.file_name == candidate.file_name
                                and document.title == candidate.title
                                and document.storage_path == candidate.storage_path
                                and document.sha256 == sha256
                                and document.mime_type == mime_type
                                and document.content_bytes == downloaded.body
                            )
                            if unchanged:
                                document.metadata_json = _candidate_metadata(candidate)
                                documents_skipped += 1
                                documents_unchanged += 1
                                self._append_document_event(
                                    events=document_events,
                                    status="unchanged",
                                    tender_external_id=tender.external_id,
                                    source_url=candidate.source_url,
                                    file_name=candidate.file_name,
                                    detail="unchanged",
                                    decision=governance.decision,
                                    size_bytes=len(downloaded.body),
                                )
                                self._record_download_execution(
                                    resource_id=governance.resource_id,
                                    status="unchanged",
                                    decision_snapshot=governance.decision,
                                    bytes_downloaded=0,
                                    error_summary=None,
                                    tender_external_id=tender.external_id,
                                    source_url=candidate.source_url,
                                    file_name=candidate.file_name,
                                    ingestion_run_id=str(run.id),
                                )
                                logger.info(
                                    "Document downloaded tender=%s status=skipped url=%s reason=unchanged",
                                    tender.external_id,
                                    candidate.source_url,
                                )
                            else:
                                document.document_type = candidate.document_type
                                document.file_name = candidate.file_name
                                document.title = candidate.title
                                document.source_url = candidate.source_url
                                document.storage_path = candidate.storage_path
                                document.sha256 = sha256
                                document.metadata_json = _candidate_metadata(candidate)
                                document.mime_type = mime_type
                                document.downloaded_at = downloaded.downloaded_at
                                document.content_bytes = downloaded.body
                                documents_written += 1
                                documents_downloaded += 1
                                self._append_document_event(
                                    events=document_events,
                                    status="downloaded",
                                    tender_external_id=tender.external_id,
                                    source_url=candidate.source_url,
                                    file_name=candidate.file_name,
                                    detail="updated",
                                    decision=governance.decision,
                                    size_bytes=len(downloaded.body),
                                )
                                self._record_download_execution(
                                    resource_id=governance.resource_id,
                                    status="downloaded",
                                    decision_snapshot=governance.decision,
                                    bytes_downloaded=len(downloaded.body),
                                    error_summary=None,
                                    tender_external_id=tender.external_id,
                                    source_url=candidate.source_url,
                                    file_name=candidate.file_name,
                                    ingestion_run_id=str(run.id),
                                )
                                logger.info(
                                    "Document downloaded tender=%s status=updated url=%s sha256=%s bytes=%s",
                                    tender.external_id,
                                    candidate.source_url,
                                    sha256,
                                    len(downloaded.body),
                                )

                        if (documents_written + documents_failed + documents_skipped) % PROGRESS_LOG_EVERY_DOCUMENTS == 0:
                            logger.info(
                                "Document fetch progress tenders_seen=%s/%s documents_detected=%s documents_written=%s documents_skipped=%s documents_failed=%s documents_deduplicated=%s mb_downloaded=%s",
                                tender_index,
                                len(tenders),
                                documents_detected,
                                documents_written,
                                documents_skipped,
                                documents_failed,
                                documents_deduplicated,
                                mb_from_bytes(bytes_downloaded),
                            )

                        run.records_seen = tender_index
                        run.records_written = documents_written
                        run.metadata_json = self._build_run_metadata(
                            run=run,
                            documents_detected=documents_detected,
                            documents_written=documents_written,
                            documents_failed=documents_failed,
                            documents_skipped=documents_skipped,
                            documents_deduplicated=documents_deduplicated,
                            bytes_downloaded=bytes_downloaded,
                            failed_documents=failed_documents,
                            current_tender_external_id=tender.external_id,
                            current_document_url=candidate.source_url,
                            documents_downloaded=documents_downloaded,
                            documents_unchanged=documents_unchanged,
                            documents_timeout=documents_timeout,
                            documents_deferred_large_file=documents_deferred_large_file,
                            documents_blocked_by_policy=documents_blocked_by_policy,
                            documents_sample_only=documents_sample_only,
                            document_events=document_events,
                        )
                        session.commit()

                    run.records_seen = tender_index
                    run.records_written = documents_written
                    run.metadata_json = self._build_run_metadata(
                        run=run,
                        documents_detected=documents_detected,
                        documents_written=documents_written,
                        documents_failed=documents_failed,
                        documents_skipped=documents_skipped,
                        documents_deduplicated=documents_deduplicated,
                        bytes_downloaded=bytes_downloaded,
                        failed_documents=failed_documents,
                        current_tender_external_id=tender.external_id,
                        current_document_url=None,
                        documents_downloaded=documents_downloaded,
                        documents_unchanged=documents_unchanged,
                        documents_timeout=documents_timeout,
                        documents_deferred_large_file=documents_deferred_large_file,
                        documents_blocked_by_policy=documents_blocked_by_policy,
                        documents_sample_only=documents_sample_only,
                        document_events=document_events,
                    )
                    session.commit()

                    if tender_index % PROGRESS_LOG_EVERY_TENDERS == 0:
                        logger.info(
                            "Tender fetch progress tenders_seen=%s/%s documents_detected=%s documents_written=%s documents_skipped=%s documents_failed=%s documents_deduplicated=%s mb_downloaded=%s",
                            tender_index,
                            len(tenders),
                            documents_detected,
                            documents_written,
                            documents_skipped,
                            documents_failed,
                            documents_deduplicated,
                            mb_from_bytes(bytes_downloaded),
                        )

                run.status = "completed"
                run.finished_at = datetime.now(UTC)
                run.records_seen = len(tenders)
                run.records_written = documents_written
                run.metadata_json = self._build_run_metadata(
                    run=run,
                    documents_detected=documents_detected,
                    documents_written=documents_written,
                    documents_failed=documents_failed,
                    documents_skipped=documents_skipped,
                    documents_deduplicated=documents_deduplicated,
                    bytes_downloaded=bytes_downloaded,
                    failed_documents=failed_documents,
                    current_tender_external_id=None,
                    current_document_url=None,
                    documents_downloaded=documents_downloaded,
                    documents_unchanged=documents_unchanged,
                    documents_timeout=documents_timeout,
                    documents_deferred_large_file=documents_deferred_large_file,
                    documents_blocked_by_policy=documents_blocked_by_policy,
                    documents_sample_only=documents_sample_only,
                    document_events=document_events,
                )
                session.commit()
            except Exception as exc:
                run.status = "failed"
                run.finished_at = datetime.now(UTC)
                run.error_summary = str(exc)
                run.metadata_json = self._build_run_metadata(
                    run=run,
                    documents_detected=documents_detected,
                    documents_written=documents_written,
                    documents_failed=documents_failed,
                    documents_skipped=documents_skipped,
                    documents_deduplicated=documents_deduplicated,
                    bytes_downloaded=bytes_downloaded,
                    failed_documents=failed_documents,
                    current_tender_external_id=None,
                    current_document_url=None,
                    documents_downloaded=documents_downloaded,
                    documents_unchanged=documents_unchanged,
                    documents_timeout=documents_timeout,
                    documents_deferred_large_file=documents_deferred_large_file,
                    documents_blocked_by_policy=documents_blocked_by_policy,
                    documents_sample_only=documents_sample_only,
                    document_events=document_events,
                )
                session.commit()
                raise

        return FetchTenderDocumentsResult(
            ingestion_run_id=str(run.id),
            tenders_seen=run.records_seen,
            documents_detected=run.metadata_json.get("documents_detected", 0),
            documents_written=run.records_written,
        )

    def _append_document_event(
        self,
        *,
        events: list[dict[str, str | int | float | None]],
        status: str,
        tender_external_id: str,
        source_url: str,
        file_name: str,
        detail: str | None,
        decision: str | None,
        size_bytes: int | None,
    ) -> None:
        events.append(
            {
                "status": status,
                "tender_external_id": tender_external_id,
                "source_url": source_url,
                "file_name": file_name,
                "detail": detail,
                "decision": decision,
                "size_bytes": size_bytes,
                "happened_at": datetime.now(UTC).isoformat(),
            }
        )

    def _record_download_execution(
        self,
        *,
        resource_id: str,
        status: str,
        decision_snapshot: str | None,
        bytes_downloaded: int,
        error_summary: str | None,
        tender_external_id: str,
        source_url: str,
        file_name: str,
        ingestion_run_id: str,
    ) -> None:
        self._discovery_service.record_download_execution(
            resource_id=resource_id,
            status=status,
            decision_snapshot=decision_snapshot,
            bytes_downloaded=bytes_downloaded,
            error_summary=error_summary,
            metadata_json={
                "tender_external_id": tender_external_id,
                "source_url": source_url,
                "file_name": file_name,
                "ingestion_run_id": ingestion_run_id,
                "started_at": datetime.now(UTC).isoformat(),
            },
        )

    def _ensure_source_system(self, session) -> SourceSystem:
        source_system = session.scalar(select(SourceSystem).where(SourceSystem.code == ARCE_DOCUMENT_FETCH_SOURCE_CODE))
        if source_system is None:
            source_system = SourceSystem(
                code=ARCE_DOCUMENT_FETCH_SOURCE_CODE,
                name=ARCE_DOCUMENT_FETCH_SOURCE_NAME,
                base_url=ARCE_PLIEGOS_BASE_URL,
                active=True,
            )
            session.add(source_system)
            session.flush()
        return source_system

    def _build_run_metadata(
        self,
        run: IngestionRun,
        documents_detected: int,
        documents_written: int,
        documents_failed: int,
        documents_skipped: int,
        documents_deduplicated: int,
        bytes_downloaded: int,
        failed_documents: list[dict[str, str]],
        current_tender_external_id: str | None,
        current_document_url: str | None,
        documents_downloaded: int = 0,
        documents_unchanged: int = 0,
        documents_timeout: int = 0,
        documents_deferred_large_file: int = 0,
        documents_blocked_by_policy: int = 0,
        documents_sample_only: int = 0,
        document_events: list[dict[str, str | int | float | None]] | None = None,
    ) -> dict:
        return {
            **run.metadata_json,
            "documents_detected": documents_detected,
            "documents_written": documents_written,
            "documents_failed": documents_failed,
            "documents_skipped": documents_skipped,
            "documents_deduplicated": documents_deduplicated,
            "documents_downloaded": documents_downloaded,
            "documents_unchanged": documents_unchanged,
            "documents_timeout": documents_timeout,
            "documents_deferred_large_file": documents_deferred_large_file,
            "documents_blocked_by_policy": documents_blocked_by_policy,
            "documents_sample_only": documents_sample_only,
            "bytes_downloaded": bytes_downloaded,
            "mb_downloaded": mb_from_bytes(bytes_downloaded),
            "failed_documents": failed_documents[-100:],
            "document_events": (document_events or [])[-200:],
            "current_tender_external_id": current_tender_external_id,
            "current_document_url": current_document_url,
        }

    def _select_canonical_document(self, documents: list[Document]) -> tuple[Document | None, int]:
        if not documents:
            return None, 0

        def document_rank(document: Document) -> tuple[int, int, int, int, datetime, datetime]:
            return (
                len(document.facts),
                len(document.page_texts),
                1 if document.text_extraction_status == "completed" else 0,
                1 if document.content_bytes else 0,
                document.downloaded_at or datetime.min.replace(tzinfo=UTC),
                document.created_at or datetime.min.replace(tzinfo=UTC),
            )

        canonical = max(documents, key=document_rank)
        duplicates = [document for document in documents if document.id != canonical.id]
        for duplicate in duplicates:
            if canonical.text_extraction_status != "completed" and duplicate.text_extraction_status == "completed":
                canonical.text_extraction_status = duplicate.text_extraction_status
                canonical.text_extracted_at = duplicate.text_extracted_at
                canonical.text_extraction_error = duplicate.text_extraction_error
            self._merge_document_children(canonical, duplicate)
        return canonical, len(duplicates)

    def _merge_document_children(self, canonical: Document, duplicate: Document) -> None:
        existing_pages = {(page.page_number, page.text_content) for page in canonical.page_texts}
        for page in list(duplicate.page_texts):
            if (page.page_number, page.text_content) in existing_pages:
                continue
            page.document = canonical
            existing_pages.add((page.page_number, page.text_content))

        existing_facts = {
            (fact.fact_name, fact.fact_value, fact.page_from, fact.page_to, fact.extractor_name)
            for fact in canonical.facts
        }
        for fact in list(duplicate.facts):
            fact_key = (fact.fact_name, fact.fact_value, fact.page_from, fact.page_to, fact.extractor_name)
            if fact_key in existing_facts:
                continue
            fact.document = canonical
            existing_facts.add(fact_key)
