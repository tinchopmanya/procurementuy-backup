from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel


class ResourcePriorityScoreSummary(BaseModel):
    vertical_relevance: float
    source_quality: float
    freshness: float
    joinability: float
    structural_richness: float
    size_efficiency: float
    total_score: float
    rationale: str | None
    weights_json: dict
    scored_at: datetime


class DownloadDecisionSummary(BaseModel):
    id: uuid.UUID | None = None
    decision: str
    decision_reason: str
    policy_name: str
    queue_status: str | None = None
    queue_status_updated_at: datetime | None = None
    execution_fingerprint: str | None = None
    claimed_at: datetime | None = None
    claimed_by: str | None = None
    last_run_id: uuid.UUID | None = None
    last_run_at: datetime | None = None
    last_run_status: str | None = None
    decided_at: datetime
    metadata_json: dict


class DatasetResourceSummary(BaseModel):
    id: uuid.UUID
    resource_key: str
    name: str
    resource_url: str
    format_hint: str | None
    content_type: str | None
    size_bytes: int | None
    size_mb: float | None
    etag: str | None
    last_modified: str | None
    probe_status: str
    availability_status: str
    probe_error: str | None
    discovered_at: datetime
    probed_at: datetime | None
    metadata_json: dict
    score: ResourcePriorityScoreSummary | None
    decision: DownloadDecisionSummary | None


class DatasetCatalogItem(BaseModel):
    id: uuid.UUID
    dataset_key: str
    country_code: str
    vertical_code: str
    candidate_vertical: str
    owner_name: str
    title: str
    description: str | None
    homepage_url: str
    access_mode: str
    active: bool
    metadata_json: dict
    source_system_code: str | None
    source_system_name: str | None
    resources: list[DatasetResourceSummary]


class DatasetCatalogResponse(BaseModel):
    items: list[DatasetCatalogItem]


class DiscoveryActionResponse(BaseModel):
    status: str
    datasets_seen: int
    resources_seen: int
    resources_changed: int


class DownloadQueueItem(BaseModel):
    decision_id: uuid.UUID | None = None
    resource_id: uuid.UUID
    dataset_key: str
    dataset_title: str
    owner_name: str
    candidate_vertical: str
    resource_name: str
    resource_url: str
    source_title: str | None = None
    source_label: str | None = None
    format_hint: str | None
    size_bytes: int | None
    size_mb: float | None
    total_score: float | None
    decision: str
    decision_reason: str
    adjudication_candidate: bool = False
    adjudication_hint: str | None = None
    resolution_classification: str | None = None
    resolution_reason: str | None = None
    supplier_evidence_candidate: bool = False
    supplier_evidence_hint: str | None = None
    low_value_document: bool = False
    low_value_reason: str | None = None
    queue_status: str
    queue_status_updated_at: datetime | None = None
    claimed_at: datetime | None = None
    claimed_by: str | None = None
    execution_fingerprint: str | None = None
    last_run_id: uuid.UUID | None = None
    last_run_at: datetime | None = None
    last_run_status: str | None = None
    decided_at: datetime


class DownloadQueueResponse(BaseModel):
    items: list[DownloadQueueItem]


class DownloadHistoryItem(BaseModel):
    run_id: uuid.UUID
    decision_id: uuid.UUID | None = None
    resource_id: uuid.UUID
    dataset_key: str
    dataset_title: str
    resource_name: str
    status: str
    result_status: str | None = None
    decision_snapshot: str | None
    worker_name: str | None = None
    bytes_downloaded: int
    bytes_downloaded_mb: float
    error_summary: str | None
    started_at: datetime
    finished_at: datetime | None
    metadata_json: dict


class DownloadHistoryResponse(BaseModel):
    items: list[DownloadHistoryItem]


class DownloadExecutionResponse(BaseModel):
    status: str
    claimed: int
    executed: int
    completed: int
    failed: int
    blocked: int
    deferred: int
    partial: int
    skipped: int
    run_ids: list[uuid.UUID]


class IngestionSourceItem(BaseModel):
    source_system_id: uuid.UUID
    code: str
    name: str
    base_url: str
    active: bool
    datasets_total: int
    active_resources_total: int
    latest_ingestion_started_at: datetime | None
    latest_ingestion_status: str | None


class IngestionSourcesResponse(BaseModel):
    items: list[IngestionSourceItem]
