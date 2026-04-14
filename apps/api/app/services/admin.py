from __future__ import annotations

import uuid
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import PurePosixPath
from urllib.parse import urlparse

from sqlalchemy import func, select

from app.schemas.admin import (
    DownloadsBySourceItem,
    DownloadsBySourceResponse,
    DownloadsByTypeItem,
    DownloadsByTypeResponse,
    DuplicateSignalItem,
    IssueDocumentItem,
    IssueTenderItem,
    OperationsDocumentsSummary,
    OperationsDownloadSummary,
    OperationsFactsSummary,
    OperationsIssuesResponse,
    OperationsKpiSummary,
    OperationsPipelineSummary,
    OperationsRunSummary,
    OperationsSummaryResponse,
    PipelineFunnelResponse,
    PipelineStageItem,
    ProblematicFileTypeItem,
    RecentDownloadItem,
    RecentDownloadsResponse,
    TenderLineageAlertItem,
    TenderLineageDocumentItem,
    TenderLineageResponse,
    TenderLineageScoreItem,
    TenderLineageStageItem,
    TenderLineageTaskItem,
)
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
from procurement_utils.document_targeting import classify_document_targeting


ARCE_DOCUMENT_SOURCE_CODE = "arce_tender_documents"
SUPPLIER_EVIDENCE_FACT_NAMES = ("supplier_tax_id", "award_supplier_tax_id", "supplier_name", "award_supplier_name")


@dataclass(slots=True)
class _FailureDownloadRow:
    run_started_at: datetime | None
    tender_id: uuid.UUID | None
    tender_external_id: str | None
    tender_title: str | None
    source_url: str
    source_label: str
    source_domain: str
    file_name: str | None
    extension: str
    status: str
    failure_reason: str | None
    size_bytes: int | None


@dataclass(slots=True)
class _DocumentAggregateRow:
    source_url: str
    file_name: str | None
    downloaded_at: datetime | None
    created_at: datetime
    size_bytes: int
    text_extraction_status: str | None = None


@dataclass(slots=True)
class _IssueDocumentRow:
    document_id: uuid.UUID
    tender_id: uuid.UUID
    tender_external_id: str
    tender_title: str
    file_name: str | None
    source_url: str
    size_bytes: int
    text_extraction_status: str | None
    text_extraction_error: str | None
    downloaded_at: datetime | None


@dataclass(slots=True)
class _RecentDownloadRow:
    document_id: uuid.UUID
    tender_id: uuid.UUID
    tender_external_id: str
    tender_title: str
    source_url: str
    file_name: str | None
    size_bytes: int
    downloaded_at: datetime | None
    created_at: datetime


def _pct(numerator: int, denominator: int) -> float:
    if denominator <= 0:
        return 0.0
    return float((Decimal(numerator * 100) / Decimal(denominator)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _mb(total_bytes: int | None) -> float | None:
    if total_bytes is None:
        return None
    return float((Decimal(total_bytes) / Decimal(1024 * 1024)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _extension_from(file_name: str | None, source_url: str | None) -> str:
    candidate = file_name or PurePosixPath(urlparse(source_url or "").path).name
    suffix = PurePosixPath(candidate).suffix.lower().lstrip(".")
    return suffix or "unknown"


def _source_domain(source_url: str) -> str:
    return urlparse(source_url).netloc or "unknown"


def _source_label(source_url: str) -> str:
    parsed = urlparse(source_url)
    domain = parsed.netloc or "unknown"
    path_parts = [part for part in parsed.path.split("/") if part]
    if not path_parts:
        return domain
    return f"{domain}/{path_parts[0]}"


def _failure_status(error_type: str | None, error_message: str | None) -> str:
    haystack = f"{error_type or ''} {error_message or ''}".lower()
    if "timeout" in haystack:
        return "timeout"
    if "defer" in haystack or "pending_large_file" in haystack:
        return "deferred"
    if "skip" in haystack or "unchanged" in haystack:
        return "skipped"
    return "failed"


def _coerce_int(value) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _safe_datetime_max(values: list[datetime | None]) -> datetime | None:
    present = [value for value in values if value is not None]
    return max(present) if present else None


def _supplier_evidence_text_clause():
    lowered = func.lower(func.coalesce(DocumentPageText.text_content, ""))
    return (
        lowered.like("%rut%")
        | lowered.like("%ruc%")
        | lowered.like("%razon social%")
        | lowered.like("%razón social%")
        | lowered.like("%proveedor%")
        | lowered.like("%adjudicatario%")
        | lowered.like("%oferente%")
    )


class OperationsSummaryService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager

    def get_summary(self, run_limit: int = 10) -> OperationsSummaryResponse:
        with self._session_manager.session() as session:
            metrics = self._core_metrics(session)
            recent_runs = self._recent_runs(session, run_limit=run_limit)
            fetch_runs = self._document_fetch_runs(session, run_limit=run_limit)

        downloaded_documents = sum((run.metadata_json or {}).get("documents_downloaded", run.records_written) for run in fetch_runs)
        failed_documents = sum((run.metadata_json or {}).get("documents_failed", 0) for run in fetch_runs)
        skipped_documents = sum((run.metadata_json or {}).get("documents_skipped", 0) for run in fetch_runs)
        timeout_documents = sum((run.metadata_json or {}).get("documents_timeout", 0) for run in fetch_runs)
        deferred_large_file_documents = sum((run.metadata_json or {}).get("documents_deferred_large_file", 0) for run in fetch_runs)
        blocked_by_policy_documents = sum((run.metadata_json or {}).get("documents_blocked_by_policy", 0) for run in fetch_runs)
        sample_only_documents = sum((run.metadata_json or {}).get("documents_sample_only", 0) for run in fetch_runs)

        return OperationsSummaryResponse(
            kpis=OperationsKpiSummary(
                tenders_total=metrics["tenders_total"],
                documents_total=metrics["total_documents"],
                total_downloaded_mb=_mb(metrics["total_size_bytes"]) or 0.0,
                documents_with_text=metrics["documents_with_text"],
                documents_adjudication_candidates=metrics["documents_adjudication_candidates"],
                documents_administrative_resolution_like=metrics["documents_administrative_resolution_like"],
                documents_with_archive_entry_metadata=metrics["documents_with_archive_entry_metadata"],
                documents_with_supplier_evidence=metrics["documents_with_supplier_evidence"],
                tenders_with_supplier_evidence=metrics["tenders_with_supplier_evidence"],
                documents_low_value=metrics["documents_low_value"],
                facts_total=metrics["total_facts"],
                tenders_scored=metrics["tenders_scored"],
                alerts_total=metrics["alerts_total"],
                tasks_total=metrics["tasks_total"],
            ),
            pipeline=OperationsPipelineSummary(
                tenders_total=metrics["tenders_total"],
                tenders_scored=metrics["tenders_scored"],
                alerts_total=metrics["alerts_total"],
                tenders_with_alerts=metrics["tenders_with_alerts"],
                tasks_total=metrics["tasks_total"],
                tenders_with_tasks=metrics["tenders_with_tasks"],
                last_score_at=metrics["last_score_at"],
                last_alert_at=metrics["last_alert_at"],
                last_task_at=metrics["last_task_at"],
            ),
            documents=OperationsDocumentsSummary(
                total_documents=metrics["total_documents"],
                duplicate_groups=metrics["duplicate_groups"],
                duplicate_rows=metrics["duplicate_rows"],
                total_size_bytes=metrics["total_size_bytes"],
                total_size_mb=_mb(metrics["total_size_bytes"]) or 0.0,
                documents_with_text=metrics["documents_with_text"],
                text_pages=metrics["text_pages"],
            ),
            facts=OperationsFactsSummary(
                total_facts=metrics["total_facts"],
                documents_with_facts=metrics["documents_with_facts"],
                tenders_with_facts=metrics["tenders_with_facts"],
                coverage_pct_documents_with_text=_pct(metrics["documents_with_facts"], metrics["documents_with_text"]),
                coverage_pct_tenders=_pct(metrics["tenders_with_facts"], metrics["tenders_total"]),
            ),
            downloads=OperationsDownloadSummary(
                downloaded_documents=downloaded_documents,
                failed_documents=failed_documents,
                skipped_documents=skipped_documents,
                timeout_documents=timeout_documents,
                deferred_large_file_documents=deferred_large_file_documents,
                blocked_by_policy_documents=blocked_by_policy_documents,
                sample_only_documents=sample_only_documents,
                last_download_at=metrics["last_download_at"],
            ),
            recent_runs=recent_runs,
        )

    def get_funnel(self) -> PipelineFunnelResponse:
        with self._session_manager.session() as session:
            metrics = self._core_metrics(session)
            fetch_runs = self._document_fetch_runs(session, run_limit=1)
            latest_fetch_run = fetch_runs[0] if fetch_runs else None
            latest_extraction_run = session.scalar(select(ExtractionRun).order_by(ExtractionRun.started_at.desc()))

        stages = [
            PipelineStageItem(
                key="tenders",
                label="Tenders",
                item_count=metrics["tenders_total"],
                item_label="llamados detectados",
                coverage_count=None,
                coverage_label=None,
                coverage_pct=None,
                last_updated_at=metrics["last_tender_at"],
                notes="Base operativa actual en PostgreSQL.",
            ),
            PipelineStageItem(
                key="documents",
                label="Documents",
                item_count=metrics["total_documents"],
                item_label="documentos descargados",
                coverage_count=metrics["documents_with_any_content"],
                coverage_label="tenders con documentos",
                coverage_pct=_pct(metrics["documents_with_any_content"], metrics["tenders_total"]),
                last_updated_at=metrics["last_download_at"],
                notes="Incluye pliegos y aclaraciones persistidos.",
            ),
            PipelineStageItem(
                key="page_text",
                label="Page text",
                item_count=metrics["documents_with_text"],
                item_label="documentos con texto",
                coverage_count=metrics["documents_with_text"],
                coverage_label="cobertura sobre documentos",
                coverage_pct=_pct(metrics["documents_with_text"], metrics["total_documents"]),
                last_updated_at=metrics["last_text_at"],
                notes=f"Paginas persistidas: {metrics['text_pages']}.",
            ),
            PipelineStageItem(
                key="facts",
                label="Extracted facts",
                item_count=metrics["total_facts"],
                item_label="hechos estructurados",
                coverage_count=metrics["documents_with_facts"],
                coverage_label="documentos con facts sobre documentos con texto",
                coverage_pct=_pct(metrics["documents_with_facts"], metrics["documents_with_text"]),
                last_updated_at=metrics["last_fact_at"],
                notes=f"Tenders con facts: {metrics['tenders_with_facts']}.",
            ),
            PipelineStageItem(
                key="scores",
                label="Scores",
                item_count=metrics["tenders_scored"],
                item_label="tenders scored",
                coverage_count=metrics["tenders_scored"],
                coverage_label="tenders scored sobre tenders con facts",
                coverage_pct=_pct(metrics["tenders_scored"], metrics["tenders_with_facts"]),
                last_updated_at=metrics["last_score_at"],
                notes="Scoring deterministic-first y explicable.",
            ),
            PipelineStageItem(
                key="alerts",
                label="Alerts",
                item_count=metrics["alerts_total"],
                item_label="alertas generadas",
                coverage_count=metrics["tenders_with_alerts"],
                coverage_label="tenders con alertas sobre tenders scored",
                coverage_pct=_pct(metrics["tenders_with_alerts"], metrics["tenders_scored"]),
                last_updated_at=metrics["last_alert_at"],
                notes="Se generan cuando existe una señal operativa clara.",
            ),
            PipelineStageItem(
                key="tasks",
                label="Workflow tasks",
                item_count=metrics["tasks_total"],
                item_label="tareas operativas",
                coverage_count=metrics["tenders_with_tasks"],
                coverage_label="tenders con tasks sobre tenders con alertas",
                coverage_pct=_pct(metrics["tenders_with_tasks"], metrics["tenders_with_alerts"]),
                last_updated_at=metrics["last_task_at"],
                notes=self._pipeline_task_note(latest_fetch_run, latest_extraction_run),
            ),
        ]
        return PipelineFunnelResponse(stages=stages)

    def get_recent_downloads(self, limit: int = 50, run_limit: int = 20) -> RecentDownloadsResponse:
        with self._session_manager.session() as session:
            rows = self._recent_download_rows(session, limit=limit)
            failed_rows = self._failed_download_rows(session, run_limit=run_limit)

        items = [
            RecentDownloadItem(
                document_id=document.document_id,
                happened_at=document.downloaded_at,
                run_started_at=None,
                tender_id=document.tender_id,
                tender_external_id=document.tender_external_id,
                tender_title=document.tender_title,
                source_url=document.source_url,
                source_label=_source_label(document.source_url),
                source_domain=_source_domain(document.source_url),
                file_name=document.file_name,
                extension=_extension_from(document.file_name, document.source_url),
                size_bytes=document.size_bytes,
                size_mb=_mb(document.size_bytes),
                status="downloaded",
                failure_reason=None,
                download_url=f"/api/v1/documents/{document.document_id}/download",
            )
            for document in rows
        ]
        items.extend(
            RecentDownloadItem(
                document_id=None,
                happened_at=failure.run_started_at,
                run_started_at=failure.run_started_at,
                tender_id=failure.tender_id,
                tender_external_id=failure.tender_external_id,
                tender_title=failure.tender_title,
                source_url=failure.source_url,
                source_label=failure.source_label,
                source_domain=failure.source_domain,
                file_name=failure.file_name,
                extension=failure.extension,
                size_bytes=None,
                size_mb=None,
                status=failure.status,
                failure_reason=failure.failure_reason,
                download_url=None,
            )
            for failure in failed_rows
        )
        items.sort(key=lambda item: item.happened_at or datetime.min.replace(tzinfo=UTC), reverse=True)
        return RecentDownloadsResponse(items=items[:limit])

    def get_downloads_by_source(self, run_limit: int = 20) -> DownloadsBySourceResponse:
        with self._session_manager.session() as session:
            document_rows = self._document_aggregate_rows(session)
            failed_rows = self._failed_download_rows(session, run_limit=run_limit)

        grouped: dict[str, dict] = defaultdict(
            lambda: {
                "source_label": "",
                "source_domain": "",
                "documents_total": 0,
                "total_size_bytes": 0,
                "failed_total": 0,
                "file_types": Counter(),
                "last_activity": [],
            }
        )
        for document in document_rows:
            label = _source_label(document.source_url)
            group = grouped[label]
            group["source_label"] = label
            group["source_domain"] = _source_domain(document.source_url)
            group["documents_total"] += 1
            group["total_size_bytes"] += document.size_bytes
            group["file_types"][_extension_from(document.file_name, document.source_url)] += 1
            group["last_activity"].append(document.downloaded_at or document.created_at)

        for failure in failed_rows:
            group = grouped[failure.source_label]
            group["source_label"] = failure.source_label
            group["source_domain"] = failure.source_domain
            group["failed_total"] += 1
            group["file_types"][failure.extension] += 1
            group["last_activity"].append(failure.run_started_at)

        items = [
            DownloadsBySourceItem(
                source_label=payload["source_label"],
                source_domain=payload["source_domain"],
                documents_total=payload["documents_total"],
                total_size_bytes=payload["total_size_bytes"],
                total_size_mb=_mb(payload["total_size_bytes"]) or 0.0,
                failed_total=payload["failed_total"],
                file_types=[item[0] for item in payload["file_types"].most_common(5)],
                last_activity_at=_safe_datetime_max(payload["last_activity"]),
            )
            for payload in grouped.values()
        ]
        items.sort(key=lambda item: (item.documents_total, item.total_size_bytes, item.failed_total), reverse=True)
        return DownloadsBySourceResponse(items=items)

    def get_downloads_by_type(self, run_limit: int = 20) -> DownloadsByTypeResponse:
        with self._session_manager.session() as session:
            documents = self._document_aggregate_rows(session)
            failed_rows = self._failed_download_rows(session, run_limit=run_limit)

        grouped: dict[str, dict[str, int]] = defaultdict(
            lambda: {
                "documents_total": 0,
                "total_size_bytes": 0,
                "documents_with_text": 0,
                "failed_total": 0,
            }
        )
        for document in documents:
            extension = _extension_from(document.file_name, document.source_url)
            grouped[extension]["documents_total"] += 1
            grouped[extension]["total_size_bytes"] += document.size_bytes
            if document.text_extraction_status == "completed":
                grouped[extension]["documents_with_text"] += 1

        for failure in failed_rows:
            grouped[failure.extension]["failed_total"] += 1

        items = [
            DownloadsByTypeItem(
                extension=extension,
                documents_total=payload["documents_total"],
                total_size_bytes=payload["total_size_bytes"],
                total_size_mb=_mb(payload["total_size_bytes"]) or 0.0,
                documents_with_text=payload["documents_with_text"],
                failed_total=payload["failed_total"],
            )
            for extension, payload in grouped.items()
        ]
        items.sort(key=lambda item: (item.documents_total, item.total_size_bytes, item.failed_total), reverse=True)
        return DownloadsByTypeResponse(items=items)

    def get_issues(self, limit: int = 10, run_limit: int = 20) -> OperationsIssuesResponse:
        with self._session_manager.session() as session:
            failed_rows = self._failed_download_rows(session, run_limit=run_limit)
            all_documents = self._issue_document_rows(session)
            heavy_rows = self._heavy_issue_document_rows(session, limit=limit)
            missing_text_rows = self._missing_text_issue_document_rows(session, limit=limit)

            tender_fact_counts = self._tender_fact_counts(session)
            tender_document_counts = self._tender_document_counts(session)
            tender_alert_counts = self._tender_alert_counts(session)
            tender_task_counts = self._tender_task_counts(session)
            tenders = session.scalars(select(Tender).order_by(Tender.published_at.desc().nullslast(), Tender.created_at.desc())).all()
            tender_scores = {item.tender_id for item in session.scalars(select(TenderScore)).all()}

            duplicate_counts = (
                select(
                    Document.tender_id.label("tender_id"),
                    Document.source_url.label("source_url"),
                    func.count(Document.id).label("dupe_count"),
                )
                .group_by(Document.tender_id, Document.source_url)
                .having(func.count(Document.id) > 1)
                .subquery()
            )
            duplicate_rows = session.execute(
                select(duplicate_counts.c.tender_id, Tender.external_id, duplicate_counts.c.source_url, duplicate_counts.c.dupe_count)
                .join(Tender, Tender.id == duplicate_counts.c.tender_id)
                .order_by(duplicate_counts.c.dupe_count.desc(), Tender.external_id.asc())
                .limit(limit)
            ).all()

        problematic_types = defaultdict(lambda: {"documents_total": 0, "failed_total": 0, "without_text_total": 0, "total_size_bytes": 0})
        for document in all_documents:
            extension = _extension_from(document.file_name, document.source_url)
            problematic_types[extension]["documents_total"] += 1
            problematic_types[extension]["total_size_bytes"] += document.size_bytes
            if document.text_extraction_status != "completed":
                problematic_types[extension]["without_text_total"] += 1
        for failure in failed_rows:
            problematic_types[failure.extension]["failed_total"] += 1

        return OperationsIssuesResponse(
            recent_timeouts=[
                IssueDocumentItem(
                    document_id=None,
                    tender_id=row.tender_id,
                    tender_external_id=row.tender_external_id,
                    tender_title=row.tender_title,
                    file_name=row.file_name,
                    source_url=row.source_url,
                    extension=row.extension,
                    size_bytes=None,
                    size_mb=None,
                    status=row.status,
                    detail=row.failure_reason,
                    happened_at=row.run_started_at,
                    download_url=None,
                )
                for row in failed_rows
                if row.status == "timeout"
            ][:limit],
            governed_documents=[
                IssueDocumentItem(
                    document_id=None,
                    tender_id=row.tender_id,
                    tender_external_id=row.tender_external_id,
                    tender_title=row.tender_title,
                    file_name=row.file_name,
                    source_url=row.source_url,
                    extension=row.extension,
                    size_bytes=row.size_bytes,
                    size_mb=_mb(row.size_bytes),
                    status=row.status,
                    detail=row.failure_reason,
                    happened_at=row.run_started_at,
                    download_url=None,
                )
                for row in failed_rows
                if row.status in {"deferred_large_file", "blocked_by_policy", "sample_only", "skipped"}
            ][:limit],
            heavy_files=[
                self._issue_document_from_row(row=document, status="downloaded", detail=None)
                for document in heavy_rows
            ],
            documents_without_text=[
                self._issue_document_from_row(
                    row=document,
                    status=document.text_extraction_status,
                    detail=document.text_extraction_error,
                )
                for document in missing_text_rows
            ],
            tenders_without_facts=[
                self._issue_tender_from_tender(
                    tender=tender,
                    documents_total=tender_document_counts.get(tender.id, 0),
                    facts_total=tender_fact_counts.get(tender.id, 0),
                    alerts_total=tender_alert_counts.get(tender.id, 0),
                    tasks_total=tender_task_counts.get(tender.id, 0),
                )
                for tender in tenders
                if tender_fact_counts.get(tender.id, 0) == 0
            ][:limit],
            tenders_without_score=[
                self._issue_tender_from_tender(
                    tender=tender,
                    documents_total=tender_document_counts.get(tender.id, 0),
                    facts_total=tender_fact_counts.get(tender.id, 0),
                    alerts_total=tender_alert_counts.get(tender.id, 0),
                    tasks_total=tender_task_counts.get(tender.id, 0),
                )
                for tender in tenders
                if tender.id not in tender_scores
            ][:limit],
            duplicate_signals=[
                DuplicateSignalItem(
                    tender_id=tender_id,
                    tender_external_id=external_id,
                    source_url=source_url,
                    duplicate_count=duplicate_count,
                )
                for tender_id, external_id, source_url, duplicate_count in duplicate_rows
            ],
            problematic_file_types=[
                ProblematicFileTypeItem(
                    extension=extension,
                    documents_total=payload["documents_total"],
                    failed_total=payload["failed_total"],
                    without_text_total=payload["without_text_total"],
                    total_size_mb=_mb(payload["total_size_bytes"]) or 0.0,
                )
                for extension, payload in sorted(
                    problematic_types.items(),
                    key=lambda item: (item[1]["failed_total"], item[1]["without_text_total"], item[1]["total_size_bytes"]),
                    reverse=True,
                )[:limit]
            ],
        )

    def get_tender_lineage(self, tender_id_or_external_id: str) -> TenderLineageResponse:
        with self._session_manager.session() as session:
            tender = self._get_tender(session, tender_id_or_external_id)
            documents = session.scalars(
                select(Document)
                .where(Document.tender_id == tender.id)
                .order_by(Document.downloaded_at.desc().nullslast(), Document.created_at.desc())
            ).all()
            page_counts = {
                document_id: count
                for document_id, count in session.execute(
                    select(DocumentPageText.document_id, func.count(DocumentPageText.id))
                    .join(Document, Document.id == DocumentPageText.document_id)
                    .where(Document.tender_id == tender.id)
                    .group_by(DocumentPageText.document_id)
                ).all()
            }
            fact_counts = {
                document_id: count
                for document_id, count in session.execute(
                    select(ExtractedFact.document_id, func.count(ExtractedFact.id))
                    .join(Document, Document.id == ExtractedFact.document_id)
                    .where(Document.tender_id == tender.id)
                    .group_by(ExtractedFact.document_id)
                ).all()
            }
            total_facts = sum(fact_counts.values())
            score = session.scalar(select(TenderScore).where(TenderScore.tender_id == tender.id))
            alerts = session.scalars(select(Alert).where(Alert.tender_id == tender.id).order_by(Alert.triggered_at.desc())).all()
            tasks = session.scalars(select(WorkflowTask).where(WorkflowTask.tender_id == tender.id).order_by(WorkflowTask.updated_at.desc())).all()

        documents_with_text = sum(1 for document in documents if document.text_extraction_status == "completed")
        documents_with_facts = sum(1 for document in documents if fact_counts.get(document.id, 0) > 0)
        stages = [
            TenderLineageStageItem(
                key="tender",
                label="Tender",
                count=1,
                status="ready",
                detail="Llamado base detectado en PostgreSQL.",
                last_updated_at=tender.created_at,
            ),
            TenderLineageStageItem(
                key="documents",
                label="Documents",
                count=len(documents),
                status="ready" if documents else "pending",
                detail="Documentos asociados al tender.",
                last_updated_at=_safe_datetime_max([document.downloaded_at for document in documents]),
            ),
            TenderLineageStageItem(
                key="page_text",
                label="Page text",
                count=documents_with_text,
                status="ready" if documents_with_text else ("pending" if documents else "blocked"),
                detail=f"{documents_with_text} de {len(documents)} documentos con texto extraido.",
                last_updated_at=_safe_datetime_max([document.text_extracted_at for document in documents]),
            ),
            TenderLineageStageItem(
                key="facts",
                label="Facts",
                count=total_facts,
                status="ready" if total_facts else ("pending" if documents_with_text else "blocked"),
                detail=f"{documents_with_facts} documentos aportaron facts.",
                last_updated_at=_safe_datetime_max([document.created_at for document in documents if fact_counts.get(document.id, 0) > 0]),
            ),
            TenderLineageStageItem(
                key="score",
                label="Score",
                count=1 if score else 0,
                status="ready" if score else ("pending" if total_facts else "blocked"),
                detail="Scoring operativo disponible." if score else "Sin scoring persistido.",
                last_updated_at=score.scored_at if score else None,
            ),
            TenderLineageStageItem(
                key="alerts",
                label="Alerts",
                count=len(alerts),
                status="ready" if alerts else ("pending" if score else "blocked"),
                detail=f"{len(alerts)} alertas generadas.",
                last_updated_at=_safe_datetime_max([alert.updated_at for alert in alerts]),
            ),
            TenderLineageStageItem(
                key="tasks",
                label="Workflow tasks",
                count=len(tasks),
                status="ready" if tasks else ("pending" if alerts else "blocked"),
                detail=f"{len(tasks)} tareas operativas.",
                last_updated_at=_safe_datetime_max([task.updated_at for task in tasks]),
            ),
        ]

        return TenderLineageResponse(
            tender_id=tender.id,
            external_id=tender.external_id,
            title=tender.title,
            status=tender.status,
            closing_at=tender.closing_at,
            stages=stages,
            documents=[
                TenderLineageDocumentItem(
                    document_id=document.id,
                    file_name=document.file_name,
                    title=document.title,
                    document_type=document.document_type,
                    source_url=document.source_url,
                    extension=_extension_from(document.file_name, document.source_url),
                    mime_type=document.mime_type,
                    size_bytes=len(document.content_bytes or b""),
                    size_mb=_mb(len(document.content_bytes or b"")) or 0.0,
                    text_extraction_status=document.text_extraction_status,
                    text_page_count=page_counts.get(document.id, 0),
                    facts_count=fact_counts.get(document.id, 0),
                    downloaded_at=document.downloaded_at,
                    text_extracted_at=document.text_extracted_at,
                    text_extraction_error=document.text_extraction_error,
                )
                for document in documents
            ],
            score=(
                TenderLineageScoreItem(
                    scorer_name=score.scorer_name,
                    opportunity_score=score.opportunity_score,
                    opportunity_bucket=score.opportunity_bucket,
                    risk_score=score.risk_score,
                    risk_bucket=score.risk_bucket,
                    scored_at=score.scored_at,
                )
                if score
                else None
            ),
            alerts=[
                TenderLineageAlertItem(
                    alert_type=alert.alert_type,
                    severity=alert.severity,
                    message=alert.message,
                    triggered_at=alert.triggered_at,
                    updated_at=alert.updated_at,
                )
                for alert in alerts
            ],
            tasks=[
                TenderLineageTaskItem(
                    task_type=task.task_type,
                    title=task.title,
                    status=task.status,
                    updated_at=task.updated_at,
                    closed_at=task.closed_at,
                )
                for task in tasks
            ],
        )

    def _core_metrics(self, session) -> dict[str, int | datetime | None]:
        document_rows = session.execute(select(Document.document_type, Document.file_name, Document.title, Document.metadata_json)).all()
        documents_adjudication_candidates = 0
        documents_administrative_resolution_like = 0
        documents_low_value = 0
        for row in document_rows:
            targeting = classify_document_targeting(
                document_type=row.document_type,
                file_name=row.file_name,
                title=row.title,
                source_label=(row.metadata_json or {}).get("source_label"),
                link_text=(row.metadata_json or {}).get("source_link_text"),
                link_context=(row.metadata_json or {}).get("source_link_context"),
            )
            if targeting.adjudication_candidate:
                documents_adjudication_candidates += 1
            if targeting.resolution_classification in {
                "prorroga_ampliacion_modificacion",
                "aprobacion_pliego_o_llamado",
                "aclaracion_o_circular",
                "resolution_generic",
            }:
                documents_administrative_resolution_like += 1
            if targeting.low_value_document:
                documents_low_value += 1
        duplicate_counts = (
            select(
                Document.tender_id.label("tender_id"),
                Document.source_url.label("source_url"),
                func.count(Document.id).label("dupe_count"),
            )
            .group_by(Document.tender_id, Document.source_url)
            .having(func.count(Document.id) > 1)
            .subquery()
        )
        return {
            "tenders_total": session.scalar(select(func.count()).select_from(Tender)) or 0,
            "tenders_scored": session.scalar(select(func.count()).select_from(TenderScore)) or 0,
            "alerts_total": session.scalar(select(func.count()).select_from(Alert)) or 0,
            "tenders_with_alerts": session.scalar(select(func.count(func.distinct(Alert.tender_id)))) or 0,
            "tasks_total": session.scalar(select(func.count()).select_from(WorkflowTask)) or 0,
            "tenders_with_tasks": session.scalar(select(func.count(func.distinct(WorkflowTask.tender_id)))) or 0,
            "last_score_at": session.scalar(select(func.max(TenderScore.scored_at))),
            "last_alert_at": session.scalar(select(func.max(Alert.updated_at))),
            "last_task_at": session.scalar(select(func.max(WorkflowTask.updated_at))),
            "total_documents": session.scalar(select(func.count()).select_from(Document)) or 0,
            "documents_with_any_content": session.scalar(
                select(func.count(func.distinct(Document.tender_id))).where(Document.content_bytes.is_not(None))
            )
            or 0,
            "duplicate_groups": session.scalar(select(func.count()).select_from(duplicate_counts)) or 0,
            "duplicate_rows": session.scalar(select(func.coalesce(func.sum(duplicate_counts.c.dupe_count - 1), 0))) or 0,
            "total_size_bytes": session.scalar(select(func.coalesce(func.sum(func.length(Document.content_bytes)), 0))) or 0,
            "documents_with_text": session.scalar(
                select(func.count()).select_from(Document).where(Document.text_extraction_status == "completed")
            )
            or 0,
            "documents_adjudication_candidates": documents_adjudication_candidates,
            "documents_administrative_resolution_like": documents_administrative_resolution_like,
            "documents_with_archive_entry_metadata": session.scalar(
                select(func.count()).select_from(Document).where(func.coalesce(Document.metadata_json["archive_prioritized_entry_name"].as_string(), "") != "")
            )
            or 0,
            "text_pages": session.scalar(select(func.count()).select_from(DocumentPageText)) or 0,
            "documents_with_supplier_evidence": (
                session.scalar(
                    select(func.count(func.distinct(Document.id)))
                    .select_from(Document)
                    .join(DocumentPageText, DocumentPageText.document_id == Document.id, isouter=True)
                    .join(ExtractedFact, ExtractedFact.document_id == Document.id, isouter=True)
                    .where(
                        _supplier_evidence_text_clause()
                        | (ExtractedFact.fact_name.in_(SUPPLIER_EVIDENCE_FACT_NAMES))
                    )
                )
                or 0
            ),
            "tenders_with_supplier_evidence": (
                session.scalar(
                    select(func.count(func.distinct(Document.tender_id)))
                    .select_from(Document)
                    .join(DocumentPageText, DocumentPageText.document_id == Document.id, isouter=True)
                    .join(ExtractedFact, ExtractedFact.document_id == Document.id, isouter=True)
                    .where(
                        _supplier_evidence_text_clause()
                        | (ExtractedFact.fact_name.in_(SUPPLIER_EVIDENCE_FACT_NAMES))
                    )
                )
                or 0
            ),
            "documents_low_value": documents_low_value,
            "total_facts": session.scalar(select(func.count()).select_from(ExtractedFact)) or 0,
            "documents_with_facts": session.scalar(select(func.count(func.distinct(ExtractedFact.document_id)))) or 0,
            "tenders_with_facts": session.scalar(
                select(func.count(func.distinct(Document.tender_id)))
                .select_from(ExtractedFact)
                .join(Document, Document.id == ExtractedFact.document_id)
            )
            or 0,
            "last_tender_at": session.scalar(select(func.max(Tender.created_at))),
            "last_download_at": session.scalar(select(func.max(Document.downloaded_at))),
            "last_text_at": session.scalar(select(func.max(Document.text_extracted_at))),
            "last_fact_at": session.scalar(select(func.max(ExtractedFact.created_at))),
        }

    def _recent_runs(self, session, run_limit: int) -> list[OperationsRunSummary]:
        ingestion_rows = session.execute(
            select(IngestionRun, SourceSystem)
            .join(SourceSystem, SourceSystem.id == IngestionRun.source_system_id)
            .order_by(IngestionRun.started_at.desc())
            .limit(run_limit)
        ).all()
        extraction_runs = session.scalars(select(ExtractionRun).order_by(ExtractionRun.started_at.desc()).limit(run_limit)).all()

        recent_runs = [
            OperationsRunSummary(
                run_type="ingestion",
                job_code=source_system.code,
                job_name=source_system.name,
                status=run.status,
                records_seen=run.records_seen,
                records_written=run.records_written,
                metadata_json=run.metadata_json,
                error_summary=run.error_summary,
                started_at=run.started_at,
                finished_at=run.finished_at,
            )
            for run, source_system in ingestion_rows
        ]
        recent_runs.extend(
            OperationsRunSummary(
                run_type="extraction",
                job_code=run.extractor_name,
                job_name=run.extractor_name,
                status=run.status,
                records_seen=run.documents_seen,
                records_written=run.facts_written,
                metadata_json={},
                error_summary=run.error_summary,
                started_at=run.started_at,
                finished_at=run.finished_at,
            )
            for run in extraction_runs
        )
        return sorted(recent_runs, key=lambda item: item.started_at, reverse=True)[:run_limit]

    def _document_fetch_runs(self, session, run_limit: int) -> list[IngestionRun]:
        return session.scalars(
            select(IngestionRun)
            .join(SourceSystem, SourceSystem.id == IngestionRun.source_system_id)
            .where(SourceSystem.code == ARCE_DOCUMENT_SOURCE_CODE)
            .order_by(IngestionRun.started_at.desc())
            .limit(run_limit)
        ).all()

    def _failed_download_rows(self, session, run_limit: int) -> list[_FailureDownloadRow]:
        fetch_runs = self._document_fetch_runs(session, run_limit=run_limit)
        tender_external_ids = {
            item.get("tender_external_id")
            for run in fetch_runs
            for item in (run.metadata_json or {}).get("failed_documents", [])
            if item.get("tender_external_id")
        }
        tender_external_ids.update(
            item.get("tender_external_id")
            for run in fetch_runs
            for item in (run.metadata_json or {}).get("document_events", [])
            if item.get("tender_external_id")
        )
        tenders = (
            {
                tender.external_id: tender
                for tender in session.scalars(select(Tender).where(Tender.external_id.in_(tender_external_ids))).all()
            }
            if tender_external_ids
            else {}
        )

        failed_rows: list[_FailureDownloadRow] = []
        for run in fetch_runs:
            metadata = run.metadata_json or {}
            event_rows = metadata.get("document_events", [])
            if event_rows:
                for item in event_rows:
                    source_url = item.get("source_url")
                    status = (item.get("status") or "").lower()
                    if not source_url or status == "downloaded":
                        continue
                    tender = tenders.get(item.get("tender_external_id"))
                    failed_rows.append(
                        _FailureDownloadRow(
                            run_started_at=run.started_at,
                            tender_id=tender.id if tender else None,
                            tender_external_id=item.get("tender_external_id"),
                            tender_title=tender.title if tender else None,
                            source_url=source_url,
                            source_label=_source_label(source_url),
                            source_domain=_source_domain(source_url),
                            file_name=item.get("file_name") or (PurePosixPath(urlparse(source_url).path).name or None),
                            extension=_extension_from(item.get("file_name"), source_url),
                            status=status,
                            failure_reason=item.get("detail") or item.get("decision"),
                            size_bytes=_coerce_int(item.get("size_bytes")),
                        )
                    )
                continue

            for item in metadata.get("failed_documents", []):
                source_url = item.get("source_url")
                if not source_url:
                    continue
                tender = tenders.get(item.get("tender_external_id"))
                failed_rows.append(
                    _FailureDownloadRow(
                        run_started_at=run.started_at,
                        tender_id=tender.id if tender else None,
                        tender_external_id=item.get("tender_external_id"),
                        tender_title=tender.title if tender else None,
                        source_url=source_url,
                        source_label=_source_label(source_url),
                        source_domain=_source_domain(source_url),
                        file_name=item.get("file_name") or (PurePosixPath(urlparse(source_url).path).name or None),
                        extension=_extension_from(item.get("file_name"), source_url),
                        status=_failure_status(item.get("error_type"), item.get("error")),
                        failure_reason=item.get("error"),
                        size_bytes=None,
                    )
                )
        failed_rows.sort(key=lambda item: item.run_started_at or datetime.min.replace(tzinfo=UTC), reverse=True)
        return failed_rows

    def _tender_fact_counts(self, session) -> dict[uuid.UUID, int]:
        return {
            tender_id: count
            for tender_id, count in session.execute(
                select(Document.tender_id, func.count(ExtractedFact.id))
                .join(ExtractedFact, ExtractedFact.document_id == Document.id)
                .group_by(Document.tender_id)
            ).all()
        }

    def _tender_document_counts(self, session) -> dict[uuid.UUID, int]:
        return {
            tender_id: count
            for tender_id, count in session.execute(select(Document.tender_id, func.count(Document.id)).group_by(Document.tender_id)).all()
        }

    def _tender_alert_counts(self, session) -> dict[uuid.UUID, int]:
        return {
            tender_id: count
            for tender_id, count in session.execute(select(Alert.tender_id, func.count(Alert.id)).group_by(Alert.tender_id)).all()
        }

    def _tender_task_counts(self, session) -> dict[uuid.UUID, int]:
        return {
            tender_id: count
            for tender_id, count in session.execute(
                select(WorkflowTask.tender_id, func.count(WorkflowTask.id)).group_by(WorkflowTask.tender_id)
            ).all()
        }

    def _document_aggregate_rows(self, session) -> list[_DocumentAggregateRow]:
        size_bytes = func.coalesce(func.length(Document.content_bytes), 0)
        return [
            _DocumentAggregateRow(
                source_url=source_url,
                file_name=file_name,
                downloaded_at=downloaded_at,
                created_at=created_at,
                size_bytes=int(row_size_bytes or 0),
                text_extraction_status=text_extraction_status,
            )
            for source_url, file_name, downloaded_at, created_at, row_size_bytes, text_extraction_status in session.execute(
                select(
                    Document.source_url,
                    Document.file_name,
                    Document.downloaded_at,
                    Document.created_at,
                    size_bytes,
                    Document.text_extraction_status,
                )
            ).all()
        ]

    def _recent_download_rows(self, session, limit: int) -> list[_RecentDownloadRow]:
        size_bytes = func.coalesce(func.length(Document.content_bytes), 0)
        return [
            _RecentDownloadRow(
                document_id=document_id,
                tender_id=tender_id,
                tender_external_id=tender_external_id,
                tender_title=tender_title,
                source_url=source_url,
                file_name=file_name,
                size_bytes=int(row_size_bytes or 0),
                downloaded_at=downloaded_at,
                created_at=created_at,
            )
            for (
                document_id,
                tender_id,
                tender_external_id,
                tender_title,
                source_url,
                file_name,
                row_size_bytes,
                downloaded_at,
                created_at,
            ) in session.execute(
                select(
                    Document.id,
                    Tender.id,
                    Tender.external_id,
                    Tender.title,
                    Document.source_url,
                    Document.file_name,
                    size_bytes,
                    Document.downloaded_at,
                    Document.created_at,
                )
                .join(Tender, Tender.id == Document.tender_id)
                .order_by(Document.downloaded_at.desc().nullslast(), Document.created_at.desc())
                .limit(limit)
            ).all()
        ]

    def _issue_document_rows(self, session) -> list[_IssueDocumentRow]:
        size_bytes = func.coalesce(func.length(Document.content_bytes), 0)
        return [
            _IssueDocumentRow(
                document_id=document_id,
                tender_id=tender_id,
                tender_external_id=tender_external_id,
                tender_title=tender_title,
                file_name=file_name,
                source_url=source_url,
                size_bytes=int(row_size_bytes or 0),
                text_extraction_status=text_extraction_status,
                text_extraction_error=text_extraction_error,
                downloaded_at=downloaded_at,
            )
            for (
                document_id,
                tender_id,
                tender_external_id,
                tender_title,
                file_name,
                source_url,
                row_size_bytes,
                text_extraction_status,
                text_extraction_error,
                downloaded_at,
            ) in session.execute(
                select(
                    Document.id,
                    Tender.id,
                    Tender.external_id,
                    Tender.title,
                    Document.file_name,
                    Document.source_url,
                    size_bytes,
                    Document.text_extraction_status,
                    Document.text_extraction_error,
                    Document.downloaded_at,
                ).join(Tender, Tender.id == Document.tender_id)
            ).all()
        ]

    def _heavy_issue_document_rows(self, session, limit: int) -> list[_IssueDocumentRow]:
        size_bytes = func.coalesce(func.length(Document.content_bytes), 0)
        return [
            _IssueDocumentRow(
                document_id=document_id,
                tender_id=tender_id,
                tender_external_id=tender_external_id,
                tender_title=tender_title,
                file_name=file_name,
                source_url=source_url,
                size_bytes=int(row_size_bytes or 0),
                text_extraction_status=text_extraction_status,
                text_extraction_error=text_extraction_error,
                downloaded_at=downloaded_at,
            )
            for (
                document_id,
                tender_id,
                tender_external_id,
                tender_title,
                file_name,
                source_url,
                row_size_bytes,
                text_extraction_status,
                text_extraction_error,
                downloaded_at,
            ) in session.execute(
                select(
                    Document.id,
                    Tender.id,
                    Tender.external_id,
                    Tender.title,
                    Document.file_name,
                    Document.source_url,
                    size_bytes,
                    Document.text_extraction_status,
                    Document.text_extraction_error,
                    Document.downloaded_at,
                )
                .join(Tender, Tender.id == Document.tender_id)
                .order_by(size_bytes.desc(), Document.downloaded_at.desc().nullslast(), Document.created_at.desc())
                .limit(limit)
            ).all()
        ]

    def _missing_text_issue_document_rows(self, session, limit: int) -> list[_IssueDocumentRow]:
        size_bytes = func.coalesce(func.length(Document.content_bytes), 0)
        return [
            _IssueDocumentRow(
                document_id=document_id,
                tender_id=tender_id,
                tender_external_id=tender_external_id,
                tender_title=tender_title,
                file_name=file_name,
                source_url=source_url,
                size_bytes=int(row_size_bytes or 0),
                text_extraction_status=text_extraction_status,
                text_extraction_error=text_extraction_error,
                downloaded_at=downloaded_at,
            )
            for (
                document_id,
                tender_id,
                tender_external_id,
                tender_title,
                file_name,
                source_url,
                row_size_bytes,
                text_extraction_status,
                text_extraction_error,
                downloaded_at,
            ) in session.execute(
                select(
                    Document.id,
                    Tender.id,
                    Tender.external_id,
                    Tender.title,
                    Document.file_name,
                    Document.source_url,
                    size_bytes,
                    Document.text_extraction_status,
                    Document.text_extraction_error,
                    Document.downloaded_at,
                )
                .join(Tender, Tender.id == Document.tender_id)
                .where(Document.text_extraction_status != "completed")
                .order_by(Document.downloaded_at.desc().nullslast(), Document.created_at.desc())
                .limit(limit)
            ).all()
        ]

    def _issue_document_from_row(self, row: _IssueDocumentRow, status: str | None, detail: str | None) -> IssueDocumentItem:
        return IssueDocumentItem(
            document_id=row.document_id,
            tender_id=row.tender_id,
            tender_external_id=row.tender_external_id,
            tender_title=row.tender_title,
            file_name=row.file_name,
            source_url=row.source_url,
            extension=_extension_from(row.file_name, row.source_url),
            size_bytes=row.size_bytes,
            size_mb=_mb(row.size_bytes),
            status=status,
            detail=detail,
            happened_at=row.downloaded_at,
            download_url=f"/api/v1/documents/{row.document_id}/download",
        )

    def _issue_tender_from_tender(
        self,
        tender: Tender,
        documents_total: int,
        facts_total: int,
        alerts_total: int,
        tasks_total: int,
    ) -> IssueTenderItem:
        return IssueTenderItem(
            tender_id=tender.id,
            external_id=tender.external_id,
            title=tender.title,
            closing_at=tender.closing_at,
            documents_total=documents_total,
            facts_total=facts_total,
            alerts_total=alerts_total,
            tasks_total=tasks_total,
        )

    def _pipeline_task_note(self, latest_fetch_run: IngestionRun | None, latest_extraction_run: ExtractionRun | None) -> str:
        if latest_fetch_run and latest_fetch_run.status == "failed":
            return f"Ultimo fetch docs fallo: {latest_fetch_run.error_summary or 'sin detalle'}"
        if latest_extraction_run and latest_extraction_run.status == "failed":
            return f"Ultima extraccion de facts fallo: {latest_extraction_run.error_summary or 'sin detalle'}"
        return "Visibilidad operativa sobre la cadena completa."

    def _get_tender(self, session, tender_id_or_external_id: str) -> Tender:
        tender = None
        try:
            tender_uuid = uuid.UUID(tender_id_or_external_id)
        except ValueError:
            tender_uuid = None

        if tender_uuid is not None:
            tender = session.scalar(select(Tender).where(Tender.id == tender_uuid))

        if tender is None:
            tender = session.scalar(select(Tender).where(Tender.external_id == tender_id_or_external_id))

        if tender is None:
            raise LookupError("tender not found")
        return tender
