from __future__ import annotations

import uuid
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


class OperationsDownloadSummary(BaseModel):
    downloaded_documents: int
    failed_documents: int
    skipped_documents: int
    timeout_documents: int
    deferred_large_file_documents: int
    blocked_by_policy_documents: int
    sample_only_documents: int
    last_download_at: datetime | None


class OperationsKpiSummary(BaseModel):
    tenders_total: int
    documents_total: int
    total_downloaded_mb: float
    documents_with_text: int
    documents_adjudication_candidates: int
    documents_administrative_resolution_like: int
    documents_with_archive_entry_metadata: int
    documents_with_supplier_evidence: int
    tenders_with_supplier_evidence: int
    documents_low_value: int
    facts_total: int
    tenders_scored: int
    alerts_total: int
    tasks_total: int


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
    kpis: OperationsKpiSummary
    pipeline: OperationsPipelineSummary
    documents: OperationsDocumentsSummary
    facts: OperationsFactsSummary
    downloads: OperationsDownloadSummary
    recent_runs: list[OperationsRunSummary]


class PipelineStageItem(BaseModel):
    key: str
    label: str
    item_count: int
    item_label: str
    coverage_count: int | None
    coverage_label: str | None
    coverage_pct: float | None
    last_updated_at: datetime | None
    notes: str | None


class PipelineFunnelResponse(BaseModel):
    stages: list[PipelineStageItem]


class RecentDownloadItem(BaseModel):
    document_id: uuid.UUID | None
    happened_at: datetime | None
    run_started_at: datetime | None
    tender_id: uuid.UUID | None
    tender_external_id: str | None
    tender_title: str | None
    source_url: str
    source_label: str
    source_domain: str
    file_name: str | None
    extension: str
    size_bytes: int | None
    size_mb: float | None
    status: str
    failure_reason: str | None
    download_url: str | None


class RecentDownloadsResponse(BaseModel):
    items: list[RecentDownloadItem]


class DownloadsBySourceItem(BaseModel):
    source_label: str
    source_domain: str
    documents_total: int
    total_size_bytes: int
    total_size_mb: float
    failed_total: int
    file_types: list[str]
    last_activity_at: datetime | None


class DownloadsBySourceResponse(BaseModel):
    items: list[DownloadsBySourceItem]


class DownloadsByTypeItem(BaseModel):
    extension: str
    documents_total: int
    total_size_bytes: int
    total_size_mb: float
    documents_with_text: int
    failed_total: int


class DownloadsByTypeResponse(BaseModel):
    items: list[DownloadsByTypeItem]


class IssueDocumentItem(BaseModel):
    document_id: uuid.UUID | None
    tender_id: uuid.UUID | None
    tender_external_id: str | None
    tender_title: str | None
    file_name: str | None
    source_url: str
    extension: str
    size_bytes: int | None
    size_mb: float | None
    status: str | None
    detail: str | None
    happened_at: datetime | None
    download_url: str | None = None


class IssueTenderItem(BaseModel):
    tender_id: uuid.UUID
    external_id: str
    title: str
    closing_at: datetime | None
    documents_total: int
    facts_total: int
    alerts_total: int
    tasks_total: int


class DuplicateSignalItem(BaseModel):
    tender_id: uuid.UUID
    tender_external_id: str
    source_url: str
    duplicate_count: int


class ProblematicFileTypeItem(BaseModel):
    extension: str
    documents_total: int
    failed_total: int
    without_text_total: int
    total_size_mb: float


class OperationsIssuesResponse(BaseModel):
    recent_timeouts: list[IssueDocumentItem]
    governed_documents: list[IssueDocumentItem]
    heavy_files: list[IssueDocumentItem]
    documents_without_text: list[IssueDocumentItem]
    tenders_without_facts: list[IssueTenderItem]
    tenders_without_score: list[IssueTenderItem]
    duplicate_signals: list[DuplicateSignalItem]
    problematic_file_types: list[ProblematicFileTypeItem]


class TenderLineageStageItem(BaseModel):
    key: str
    label: str
    count: int
    status: str
    detail: str | None
    last_updated_at: datetime | None


class TenderLineageDocumentItem(BaseModel):
    document_id: uuid.UUID
    file_name: str
    title: str | None
    document_type: str
    source_url: str
    extension: str
    mime_type: str | None
    size_bytes: int
    size_mb: float
    text_extraction_status: str
    text_page_count: int
    facts_count: int
    downloaded_at: datetime | None
    text_extracted_at: datetime | None
    text_extraction_error: str | None


class TenderLineageScoreItem(BaseModel):
    scorer_name: str
    opportunity_score: float
    opportunity_bucket: str
    risk_score: float
    risk_bucket: str
    scored_at: datetime


class TenderLineageAlertItem(BaseModel):
    alert_type: str
    severity: str
    message: str
    triggered_at: datetime
    updated_at: datetime


class TenderLineageTaskItem(BaseModel):
    task_type: str
    title: str
    status: str
    updated_at: datetime
    closed_at: datetime | None


class TenderLineageResponse(BaseModel):
    tender_id: uuid.UUID
    external_id: str
    title: str
    status: str
    closing_at: datetime | None
    stages: list[TenderLineageStageItem]
    documents: list[TenderLineageDocumentItem]
    score: TenderLineageScoreItem | None
    alerts: list[TenderLineageAlertItem]
    tasks: list[TenderLineageTaskItem]
