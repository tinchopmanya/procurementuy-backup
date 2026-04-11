from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import func, select

from app.schemas.admin import (
    OperationsDocumentsSummary,
    OperationsFactsSummary,
    OperationsPipelineSummary,
    OperationsRunSummary,
    OperationsSummaryResponse,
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


def _pct(numerator: int, denominator: int) -> float:
    if denominator <= 0:
        return 0.0
    return float((Decimal(numerator * 100) / Decimal(denominator)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _mb(total_bytes: int) -> float:
    return float((Decimal(total_bytes) / Decimal(1024 * 1024)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


class OperationsSummaryService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager

    def get_summary(self, run_limit: int = 10) -> OperationsSummaryResponse:
        with self._session_manager.session() as session:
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

            tenders_total = session.scalar(select(func.count()).select_from(Tender)) or 0
            tenders_scored = session.scalar(select(func.count()).select_from(TenderScore)) or 0
            alerts_total = session.scalar(select(func.count()).select_from(Alert)) or 0
            tenders_with_alerts = session.scalar(select(func.count(func.distinct(Alert.tender_id)))) or 0
            tasks_total = session.scalar(select(func.count()).select_from(WorkflowTask)) or 0
            tenders_with_tasks = session.scalar(select(func.count(func.distinct(WorkflowTask.tender_id)))) or 0
            last_score_at = session.scalar(select(func.max(TenderScore.scored_at)))
            last_alert_at = session.scalar(select(func.max(Alert.updated_at)))
            last_task_at = session.scalar(select(func.max(WorkflowTask.updated_at)))

            total_documents = session.scalar(select(func.count()).select_from(Document)) or 0
            duplicate_groups = session.scalar(select(func.count()).select_from(duplicate_counts)) or 0
            duplicate_rows = session.scalar(select(func.coalesce(func.sum(duplicate_counts.c.dupe_count - 1), 0))) or 0
            total_size_bytes = session.scalar(select(func.coalesce(func.sum(func.length(Document.content_bytes)), 0))) or 0
            documents_with_text = (
                session.scalar(select(func.count()).select_from(Document).where(Document.text_extraction_status == "completed")) or 0
            )
            text_pages = session.scalar(select(func.count()).select_from(DocumentPageText)) or 0

            total_facts = session.scalar(select(func.count()).select_from(ExtractedFact)) or 0
            documents_with_facts = session.scalar(select(func.count(func.distinct(ExtractedFact.document_id)))) or 0
            tenders_with_facts = (
                session.scalar(
                    select(func.count(func.distinct(Document.tender_id)))
                    .select_from(ExtractedFact)
                    .join(Document, Document.id == ExtractedFact.document_id)
                )
                or 0
            )

            ingestion_rows = session.execute(
                select(IngestionRun, SourceSystem)
                .join(SourceSystem, SourceSystem.id == IngestionRun.source_system_id)
                .order_by(IngestionRun.started_at.desc())
                .limit(run_limit)
            ).all()
            extraction_runs = session.scalars(
                select(ExtractionRun).order_by(ExtractionRun.started_at.desc()).limit(run_limit)
            ).all()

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
        recent_runs = sorted(recent_runs, key=lambda item: item.started_at, reverse=True)[:run_limit]

        return OperationsSummaryResponse(
            pipeline=OperationsPipelineSummary(
                tenders_total=tenders_total,
                tenders_scored=tenders_scored,
                alerts_total=alerts_total,
                tenders_with_alerts=tenders_with_alerts,
                tasks_total=tasks_total,
                tenders_with_tasks=tenders_with_tasks,
                last_score_at=last_score_at,
                last_alert_at=last_alert_at,
                last_task_at=last_task_at,
            ),
            documents=OperationsDocumentsSummary(
                total_documents=total_documents,
                duplicate_groups=duplicate_groups,
                duplicate_rows=duplicate_rows,
                total_size_bytes=total_size_bytes,
                total_size_mb=_mb(total_size_bytes),
                documents_with_text=documents_with_text,
                text_pages=text_pages,
            ),
            facts=OperationsFactsSummary(
                total_facts=total_facts,
                documents_with_facts=documents_with_facts,
                tenders_with_facts=tenders_with_facts,
                coverage_pct_documents_with_text=_pct(documents_with_facts, documents_with_text),
                coverage_pct_tenders=_pct(tenders_with_facts, tenders_total),
            ),
            recent_runs=recent_runs,
        )
