import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class TenderListItem(BaseModel):
    id: uuid.UUID
    external_id: str
    title: str
    summary: str | None
    status: str
    published_at: datetime | None
    closing_at: datetime | None
    created_at: datetime
    procurement_method: str | None
    source_record_id: str | None
    organization_name: str | None = None
    document_count: int = 0
    facts_count: int = 0
    alerts_count: int = 0
    tasks_count: int = 0
    latest_document_at: datetime | None = None
    scored_at: datetime | None = None
    opportunity_bucket: str | None = None
    risk_bucket: str | None = None
    primary_supplier_tax_id: str | None = None
    primary_supplier_name: str | None = None
    amount_reference: float | None = None
    amount_currency: str | None = None
    amount_uyu: float | None = None
    amount_uyu_rate_date: str | None = None
    tcr_signal_count: int = 0


class TenderListResponse(BaseModel):
    items: list[TenderListItem]


class TenderDocumentItem(BaseModel):
    id: uuid.UUID
    tender_id: uuid.UUID
    document_type: str
    file_name: str
    title: str | None
    source_url: str
    storage_path: str
    sha256: str
    mime_type: str | None
    downloaded_at: datetime | None
    created_at: datetime
    file_size_bytes: int | None = None
    file_extension: str | None = None
    source_domain: str | None = None
    text_extraction_status: str | None = None
    text_extracted_at: datetime | None = None
    download_url: str | None = None
    metadata_json: dict = Field(default_factory=dict)


class TenderDocumentsResponse(BaseModel):
    items: list[TenderDocumentItem]


class TenderSupplierSummary(BaseModel):
    tax_id: str
    name: str | None = None
    normalized_name: str | None = None
    rupe_status: str | None = None
    dgi_cert_status: str | None = None
    source_fact: str | None = None
    source_snippet: str | None = None
    link_basis: str | None = None
    link_confidence: float | None = None
    link_note: str | None = None
    historical_award_count: int = 0
    historical_amount_uyu: float | None = None
    historical_last_activity_at: str | None = None


class TenderSupplierEvidenceDocumentItem(BaseModel):
    document_id: uuid.UUID
    file_name: str
    document_type: str
    source_title: str | None = None
    source_label: str | None = None
    source_link_context: str | None = None
    text_extraction_status: str | None = None
    evidence_status: str
    evidence_score: int
    adjudication_candidate: bool = False
    adjudication_hint: str | None = None
    resolution_classification: str | None = None
    resolution_reason: str | None = None
    targeting_entry_name: str | None = None
    targeting_entry_bucket: str | None = None
    targeting_entry_rank: int | None = None
    targeting_entry_resolution_classification: str | None = None
    targeting_reasons: list[str] = []
    matched_terms: list[str]
    supplier_fact_names: list[str]
    low_value_document: bool = False
    low_value_reason: str | None = None
    strongest_supplier_fact_name: str | None = None
    strongest_supplier_fact_confidence: float | None = None
    strongest_supplier_fact_value: str | None = None
    strongest_supplier_fact_grade: str | None = None
    strongest_supplier_fact_reason: str | None = None
    strongest_supplier_fact_snippet: str | None = None
    source_url: str


class TenderTcrSignalItem(BaseModel):
    resolution_id: str
    resolution_date: str | None = None
    title: str
    organization_name: str | None = None
    topic: str | None = None
    summary: str | None = None
    source_url: str
    pdf_url: str | None = None
    match_basis: str


class TenderEnrichmentResponse(BaseModel):
    tender_id: uuid.UUID
    organization_name: str | None = None
    amount_reference: float | None = None
    amount_currency: str | None = None
    amount_uyu: float | None = None
    amount_uyu_rate_date: str | None = None
    amount_conversion_status: str
    amount_conversion_note: str | None = None
    suppliers: list[TenderSupplierSummary]
    supplier_evidence_documents: list[TenderSupplierEvidenceDocumentItem]
    tcr_signals: list[TenderTcrSignalItem]
