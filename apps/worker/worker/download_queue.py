from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime
import logging
import uuid
from urllib.error import URLError

from sqlalchemy import select

from app.services.discovery import DiscoveryGovernanceService
from procurement_db.models import DatasetCatalog, DatasetResource, Document, DownloadDecision, DownloadRun, Tender
from worker.tender_documents import DocumentDownloader, FetchTenderDocumentsService, HttpDocumentDownloader, guess_mime_type


SUPPORTED_QUEUE_DATASET_KEYS = {"uy.procurement.arce.documents"}

logger = logging.getLogger("worker.download_queue")


@dataclass(slots=True)
class ExecuteDownloadQueueResult:
    claimed: int = 0
    executed: int = 0
    completed: int = 0
    failed: int = 0
    blocked: int = 0
    deferred: int = 0
    partial: int = 0
    skipped: int = 0
    run_ids: list[str] | None = None


class DownloadQueueExecutionService:
    def __init__(
        self,
        session_manager,
        downloader: DocumentDownloader | None = None,
        worker_name: str = "execute_download_queue",
    ) -> None:
        self._session_manager = session_manager
        self._downloader = downloader or HttpDocumentDownloader()
        self._worker_name = worker_name
        self._discovery_service = DiscoveryGovernanceService(session_manager)
        self._document_helper = FetchTenderDocumentsService(session_manager, downloader=self._downloader)

    def run(self, limit: int = 10, worker_name: str | None = None) -> ExecuteDownloadQueueResult:
        effective_worker_name = worker_name or self._worker_name
        claimed_runs = self._discovery_service.claim_download_queue(worker_name=effective_worker_name, limit=limit)
        result = ExecuteDownloadQueueResult(claimed=len(claimed_runs), run_ids=[str(run.id) for run in claimed_runs])
        for run in claimed_runs:
            terminal_status = self._execute_claimed_run(str(run.id))
            result.executed += 1
            if terminal_status == "completed":
                result.completed += 1
            elif terminal_status == "failed":
                result.failed += 1
            elif terminal_status == "blocked":
                result.blocked += 1
            elif terminal_status == "deferred":
                result.deferred += 1
            elif terminal_status == "partial":
                result.partial += 1
            elif terminal_status == "skipped":
                result.skipped += 1
        return result

    def _execute_claimed_run(self, run_id: str) -> str:
        with self._session_manager.session() as session:
            run = session.scalar(select(DownloadRun).where(DownloadRun.id == uuid.UUID(run_id)))
            if run is None:
                raise LookupError(f"Download run {run_id} no existe")
            decision = session.scalar(select(DownloadDecision).where(DownloadDecision.id == run.decision_id))
            resource = session.scalar(select(DatasetResource).where(DatasetResource.id == run.resource_id))
            if decision is None or resource is None:
                self._discovery_service.finalize_download_run(
                    run_id=run_id,
                    status="failed",
                    result_status="missing_resource",
                    error_summary="decision o resource ausente al ejecutar la cola",
                )
                return "failed"
            dataset = session.scalar(select(DatasetCatalog).where(DatasetCatalog.id == resource.dataset_catalog_id))
            if dataset is None or dataset.dataset_key not in SUPPORTED_QUEUE_DATASET_KEYS:
                self._discovery_service.finalize_download_run(
                    run_id=run_id,
                    status="failed",
                    result_status="unsupported_dataset",
                    error_summary=f"dataset no soportado por queue worker: {dataset.dataset_key if dataset else 'unknown'}",
                )
                return "failed"
            if decision.decision != "download_now":
                status = "deferred" if decision.decision in {"priorizable_large", "sample_only"} else "blocked"
                self._discovery_service.finalize_download_run(
                    run_id=run_id,
                    status=status,
                    result_status=decision.decision,
                    error_summary=decision.decision_reason,
                )
                return status
            tender_external_id = resource.metadata_json.get("tender_external_id") if resource.metadata_json else None
            storage_path = resource.metadata_json.get("storage_path") if resource.metadata_json else None
            document_type = resource.metadata_json.get("document_type") if resource.metadata_json else None
            if not tender_external_id or not storage_path or not document_type:
                self._discovery_service.finalize_download_run(
                    run_id=run_id,
                    status="failed",
                    result_status="invalid_metadata",
                    error_summary="metadata insuficiente para ejecutar la descarga en cola",
                )
                return "failed"
            tender = session.scalar(select(Tender).where(Tender.external_id == tender_external_id))
            if tender is None:
                self._discovery_service.finalize_download_run(
                    run_id=run_id,
                    status="failed",
                    result_status="missing_tender",
                    error_summary=f"no existe tender {tender_external_id} para la decision reclamada",
                )
                return "failed"

        try:
            downloaded = self._downloader.download(resource.resource_url)
        except TimeoutError as exc:
            self._discovery_service.finalize_download_run(
                run_id=run_id,
                status="partial",
                result_status="timeout",
                error_summary=str(exc),
            )
            return "partial"
        except (URLError, OSError, Exception) as exc:
            self._discovery_service.finalize_download_run(
                run_id=run_id,
                status="failed",
                result_status="failed",
                error_summary=str(exc),
            )
            return "failed"

        sha256 = hashlib.sha256(downloaded.body).hexdigest()
        mime_type = guess_mime_type(resource.name, downloaded.mime_type)

        with self._session_manager.session() as session:
            tender = session.scalar(select(Tender).where(Tender.external_id == tender_external_id))
            if tender is None:
                self._discovery_service.finalize_download_run(
                    run_id=run_id,
                    status="failed",
                    result_status="missing_tender",
                    error_summary=f"no existe tender {tender_external_id} para persistir el documento",
                )
                return "failed"
            documents = session.scalars(
                select(Document)
                .where(Document.tender_id == tender.id, Document.source_url == resource.resource_url)
                .order_by(Document.created_at.desc())
            ).all()
            document, _duplicates = self._document_helper._select_canonical_document(documents)
            if document is None:
                document = Document(
                    tender_id=tender.id,
                    document_type=document_type,
                    file_name=resource.name,
                    title=resource.metadata_json.get("title"),
                    metadata_json={
                        "source_title": resource.metadata_json.get("title"),
                        "source_label": resource.metadata_json.get("source_label"),
                        "source_link_text": resource.metadata_json.get("source_link_text"),
                        "source_link_context": resource.metadata_json.get("source_link_context"),
                    },
                    source_url=resource.resource_url,
                    storage_path=storage_path,
                    sha256=sha256,
                    mime_type=mime_type,
                    downloaded_at=downloaded.downloaded_at,
                    content_bytes=downloaded.body,
                )
                session.add(document)
                persisted_result = "downloaded"
                bytes_downloaded = len(downloaded.body)
            else:
                unchanged = (
                    document.document_type == document_type
                    and document.file_name == resource.name
                    and document.source_url == resource.resource_url
                    and document.storage_path == storage_path
                    and document.sha256 == sha256
                    and document.mime_type == mime_type
                    and document.content_bytes == downloaded.body
                )
                if unchanged:
                    persisted_result = "unchanged"
                    bytes_downloaded = 0
                else:
                    document.document_type = document_type
                    document.file_name = resource.name
                    document.title = resource.metadata_json.get("title")
                    document.metadata_json = {
                        **(document.metadata_json or {}),
                        "source_title": resource.metadata_json.get("title"),
                        "source_label": resource.metadata_json.get("source_label"),
                        "source_link_text": resource.metadata_json.get("source_link_text"),
                        "source_link_context": resource.metadata_json.get("source_link_context"),
                    }
                    document.source_url = resource.resource_url
                    document.storage_path = storage_path
                    document.sha256 = sha256
                    document.mime_type = mime_type
                    document.downloaded_at = downloaded.downloaded_at
                    document.content_bytes = downloaded.body
                    persisted_result = "downloaded"
                    bytes_downloaded = len(downloaded.body)
            session.commit()

        self._discovery_service.finalize_download_run(
            run_id=run_id,
            status="completed",
            result_status=persisted_result,
            bytes_downloaded=bytes_downloaded,
            metadata_json={
                "source_url": resource.resource_url,
                "file_name": resource.name,
                "downloaded_at": downloaded.downloaded_at.isoformat(),
                "persisted_result": persisted_result,
                "execution_finished_at": datetime.now(UTC).isoformat(),
            },
        )
        return "completed"
