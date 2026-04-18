from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel


class SupplierListItem(BaseModel):
    tax_id: str
    name: str | None = None
    normalized_name: str | None = None
    rupe_status: str | None = None
    dgi_cert_status: str | None = None
    tender_count: int = 0
    award_count: int = 0
    last_activity_at: datetime | None = None


class SupplierListResponse(BaseModel):
    items: list[SupplierListItem]


class SupplierEvidenceItem(BaseModel):
    source_type: str
    label: str
    checked_at: datetime | None = None
    source_url: str | None = None
    detail: str | None = None


class SupplierAwardItem(BaseModel):
    tender_id: str
    tender_external_id: str
    tender_title: str
    relation_type: str
    source_type: str | None = None
    organization_name: str | None = None
    published_at: datetime | None = None
    closing_at: datetime | None = None
    award_status: str | None = None
    amount_reference: float | None = None
    amount_currency: str | None = None
    amount_uyu: float | None = None
    amount_uyu_rate_date: date | None = None
    amount_calc_mode: str | None = None
    source_url: str | None = None
    award_document_url: str | None = None


class SupplierFrequentItem(BaseModel):
    value: str
    count: int


class SupplierDetailResponse(BaseModel):
    tax_id: str
    name: str | None = None
    normalized_name: str | None = None
    rupe_status: str | None = None
    rupe_country: str | None = None
    rupe_address: str | None = None
    rupe_locality: str | None = None
    rupe_department: str | None = None
    rupe_updated_at: datetime | None = None
    dgi_cert_status: str | None = None
    dgi_cert_issue_date: date | None = None
    dgi_cert_expiry_date: date | None = None
    dgi_denomination: str | None = None
    dgi_fiscal_address: str | None = None
    dgi_checked_at: datetime | None = None
    dgi_status_note: str | None = None
    tender_count: int = 0
    award_count: int = 0
    historical_amount_uyu: float | None = None
    last_activity_at: datetime | None = None
    frequent_organizations: list[SupplierFrequentItem]
    frequent_categories: list[SupplierFrequentItem]
    evidence: list[SupplierEvidenceItem]


class SupplierAwardsResponse(BaseModel):
    items: list[SupplierAwardItem]


class EntityIdentifierItem(BaseModel):
    id: str
    scheme_code: str
    raw_value: str
    normalized_value: str
    is_primary: bool
    is_active: bool
    review_status: str


class EntityProcurementViewResponse(BaseModel):
    supplier_view_id: str
    entity_id: str
    supplier_id: str | None = None
    tax_id: str | None = None
    canonical_name: str | None = None
    normalized_name: str | None = None
    rupe_status: str | None = None
    dgi_cert_status: str | None = None
    coverage_status: str | None = None
    last_activity_at: datetime | None = None


class EntityDetailResponse(BaseModel):
    entity_id: str
    entity_type: str
    canonical_name: str | None = None
    normalized_name: str | None = None
    lifecycle_status: str
    identifiers: list[EntityIdentifierItem]
    procurement: EntityProcurementViewResponse | None = None


class SupplierLookupCandidateItem(BaseModel):
    entity_id: str
    canonical_name: str | None = None
    normalized_name: str | None = None
    identifier_id: str
    scheme_code: str
    normalized_value: str
    is_primary: bool
    review_status: str


class EnrichmentSyncResponse(BaseModel):
    source_code: str
    status: str
    records_seen: int
    records_written: int
    metadata: dict
