from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class OperationsPipelineSummary(BaseModel):
    tenders_total: int
    tenders_scored: int
    alerts_total: int
    tenders_with_alerts: int
    tasks_total: int
    tenders_with_tasks: int
    last_score_at: datetime | None
    last_alert_at: datetime | None
    last_task_at: datetime | None


class OperationsDocumentsSummary(BaseModel):
    total_documents: int
    duplicate_groups: int
    duplicate_rows: int
    total_size_bytes: int
    total_size_mb: float
    documents_with_text: int
    text_pages: int


class OperationsFactsSummary(BaseModel):
    total_facts: int
    documents_with_facts: int
    tenders_with_facts: int
    coverage_pct_documents_with_text: float
    coverage_pct_tenders: float


class OperationsRunSummary(BaseModel):
    run_type: str
    job_code: str
    job_name: str
    status: str
    records_seen: int
    records_written: int
    metadata_json: dict
    error_summary: str | None
    started_at: datetime
    finished_at: datetime | None


class OperationsSummaryResponse(BaseModel):
    pipeline: OperationsPipelineSummary
    documents: OperationsDocumentsSummary
    facts: OperationsFactsSummary
    recent_runs: list[OperationsRunSummary]
