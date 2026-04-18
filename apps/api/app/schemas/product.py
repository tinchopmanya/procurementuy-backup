from datetime import date, datetime

from pydantic import BaseModel, Field


class ProductTenderListItem(BaseModel):
    id: str
    title: str
    org_id: str | None = None
    org_name: str | None = None
    procurement_type: str | None = None
    published_at: datetime | None = None
    deadline: datetime | None = None
    score_bucket: str | None = None
    docs_count: int = 0
    status: str


class ProductTenderListResponse(BaseModel):
    items: list[ProductTenderListItem]
    total: int
    page: int
    per_page: int


class ProductTenderDocumentItem(BaseModel):
    id: str
    filename: str
    pages: int = 0
    parsed: bool = False
    title: str | None = None
    document_type: str | None = None


class ProductTenderScore(BaseModel):
    opportunity: float | None = None
    risk: float | None = None
    bucket: str | None = None


class ProductTenderSupplierSummary(BaseModel):
    rut: str
    name: str | None = None
    link_basis: str | None = None
    link_confidence: float | None = None
    evidence_status: str | None = None


class ProductTenderItemSummary(BaseModel):
    description: str
    quantity: float | None = None
    unit: str | None = None
    catalog_code: str | None = None


class ProductTenderDecisionSummary(BaseModel):
    recommendation: str
    summary: str
    confidence_label: str


class ProductTenderCoverageSummary(BaseModel):
    documents_total: int = 0
    documents_parsed: int = 0
    documents_pending: int = 0
    extraction_completeness: str
    evidence_strength: str
    important_gaps: list[str] = Field(default_factory=list)


class ProductTenderSupplierSnapshot(BaseModel):
    coverage: str
    awards_count: int = 0
    recent_awards_count: int = 0
    top_orgs: list[str] = Field(default_factory=list)
    historical_amount_uyu: float | None = None
    last_activity_at: datetime | None = None


class ProductTenderNextStep(BaseModel):
    label: str
    href: str
    kind: str


class ProductTenderKeyDocumentItem(BaseModel):
    id: str
    title: str
    document_type: str | None = None
    pages: int = 0
    parsed: bool = False
    priority_reason: str
    priority_confidence: str
    signals: list[str] = Field(default_factory=list)
    evidence_count: int = 0
    segment_count: int = 0
    snippet_available: bool = False
    best_evidence: "ProductTenderKeyDocumentEvidence | None" = None


class ProductTenderKeyDocumentEvidence(BaseModel):
    snippet: str | None = None
    evidence_type: str | None = None
    page_from: int | None = None
    page_to: int | None = None
    confidence: float | None = None
    section_label: str | None = None
    segment_source: str | None = None
    insufficient_reason: str | None = None


class ProductTenderKeyFactItem(BaseModel):
    title: str
    fact_type: str | None = None
    signal_label: str
    confidence: float | None = None
    snippet: str
    document_id: str
    document_title: str
    page_from: int | None = None
    page_to: int | None = None
    section_label: str | None = None
    segment_source: str | None = None
    action_ref: str | None = None


class ProductTenderDetailResponse(BaseModel):
    id: str
    title: str
    org_name: str | None = None
    org_id: str | None = None
    procurement_type: str | None = None
    published_at: datetime | None = None
    deadline: datetime | None = None
    score: ProductTenderScore
    documents: list[ProductTenderDocumentItem]
    items: list[ProductTenderItemSummary] = Field(default_factory=list)
    source_url: str | None = None
    evidence_snapshot_id: str | None = None
    supplier_summary: ProductTenderSupplierSummary | None = None
    decision_summary: ProductTenderDecisionSummary
    coverage_summary: ProductTenderCoverageSummary
    supplier_snapshot: ProductTenderSupplierSnapshot | None = None
    key_facts: list[ProductTenderKeyFactItem] = Field(default_factory=list)
    key_documents: list[ProductTenderKeyDocumentItem] = Field(default_factory=list)
    next_steps: list[ProductTenderNextStep] = Field(default_factory=list)


class ProductFilterOption(BaseModel):
    id: str
    name: str


class ProductCodeLabelOption(BaseModel):
    code: str
    label: str


class ProductFilterOptionsResponse(BaseModel):
    orgs: list[ProductFilterOption]
    procurement_types: list[ProductCodeLabelOption]
    statuses: list[ProductCodeLabelOption]


class ProductTenderListQuery(BaseModel):
    page: int = 1
    per_page: int = 20
    org_id: str | None = None
    procurement_type: str | None = None
    date_from: date | None = None
    date_to: date | None = None
    status: str | None = None
    q: str | None = None


class ProductSupplierRegistrationStatus(BaseModel):
    status: str | None = None
    checked_at: datetime | None = None
    note: str | None = None


class ProductSupplierRegistrations(BaseModel):
    rupe: ProductSupplierRegistrationStatus
    dgi: ProductSupplierRegistrationStatus
    bcu: ProductSupplierRegistrationStatus


class ProductSupplierTopOrgItem(BaseModel):
    org_name: str
    count: int


class ProductSupplierTopRubroItem(BaseModel):
    rubro: str
    count: int


class ProductSupplierRecentAwardItem(BaseModel):
    tender_id: str
    tender_title: str
    org_name: str | None = None
    published_at: datetime | None = None
    amount_uyu: float | None = None
    amount_reference: float | None = None
    amount_currency: str | None = None
    source_type: str | None = None
    source_url: str | None = None


class ProductSupplierEvidenceSummary(BaseModel):
    coverage: str
    notes: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)


class ProductSupplierProfileResponse(BaseModel):
    rut: str
    name: str | None = None
    aliases: list[str] = Field(default_factory=list)
    registrations: ProductSupplierRegistrations
    awards_count: int = 0
    top_orgs: list[ProductSupplierTopOrgItem] = Field(default_factory=list)
    top_rubros: list[ProductSupplierTopRubroItem] = Field(default_factory=list)
    recent_awards: list[ProductSupplierRecentAwardItem] = Field(default_factory=list)
    historical_amount_uyu: float | None = None
    last_activity_at: datetime | None = None
    evidence_summary: ProductSupplierEvidenceSummary


class ProductAwardPriceBenchmarkSeriesItem(BaseModel):
    award_id: str | None = None
    ocid: str | None = None
    date: datetime | None = None
    award_price_uyu: float | None = None
    supplier: str | None = None
    supplier_tax_id: str | None = None
    organization: str | None = None
    source_url: str | None = None


class ProductAwardPriceBenchmarkSummary(BaseModel):
    sample_size: int = 0
    min_price_uyu: float | None = None
    median_price_uyu: float | None = None
    average_price_uyu: float | None = None
    max_price_uyu: float | None = None
    latest_price_uyu: float | None = None
    latest_award_at: datetime | None = None
    latest_supplier: str | None = None
    latest_organization: str | None = None
    confidence: str


class ProductAwardPriceBenchmarkCoverage(BaseModel):
    confidence: str
    comparability: str
    organization_filter_applied: bool = False
    supplier_filter_applied: bool = False
    window_months: int
    sample_size: int = 0
    sample_size_threshold: int = 5
    basis: list[str] = Field(default_factory=list)


class ProductAwardPriceBenchmarkActions(BaseModel):
    tender_href: str | None = None
    supplier_href: str | None = None


class ProductAwardPriceBenchmarkResponse(BaseModel):
    meta: dict[str, str | int | None]
    benchmark_summary: ProductAwardPriceBenchmarkSummary
    historical_series: list[ProductAwardPriceBenchmarkSeriesItem] = Field(default_factory=list)
    coverage: ProductAwardPriceBenchmarkCoverage
    warnings: list[str] = Field(default_factory=list)
    disclaimers: list[str] = Field(default_factory=list)
    actions: ProductAwardPriceBenchmarkActions


class ProductRiskRadarEvidenceItem(BaseModel):
    evidence_id: str
    signal_type: str
    label: str
    snippet: str | None = None
    document_id: str | None = None
    document_title: str | None = None
    page_from: int | None = None
    page_to: int | None = None
    source_label: str | None = None
    source_url: str | None = None
    evidence_kind: str


class ProductRiskRadarSignalItem(BaseModel):
    signal_type: str
    title: str
    severity: str
    status: str
    summary: str
    evidence_ids: list[str] = Field(default_factory=list)


class ProductRiskRadarSummary(BaseModel):
    level: str
    observed_signals: int = 0
    high_signals: int = 0
    medium_signals: int = 0
    low_signals: int = 0


class ProductRiskRadarCoverage(BaseModel):
    status: str
    documents_total: int = 0
    documents_parsed: int = 0
    extraction_completeness: str
    analyzed_signal_types: list[str] = Field(default_factory=list)
    missing_signal_types: list[str] = Field(default_factory=list)


class ProductRiskRadarActions(BaseModel):
    tender_href: str | None = None
    evidence_href: str | None = None
    graph_href: str | None = None


class ProductRiskRadarResponse(BaseModel):
    meta: dict[str, str | int | None]
    risk_summary: ProductRiskRadarSummary
    risk_signals: list[ProductRiskRadarSignalItem] = Field(default_factory=list)
    evidence: list[ProductRiskRadarEvidenceItem] = Field(default_factory=list)
    coverage: ProductRiskRadarCoverage
    warnings: list[str] = Field(default_factory=list)
    disclaimers: list[str] = Field(default_factory=list)
    actions: ProductRiskRadarActions


class ProductCompetitorConcentrationTopSupplierItem(BaseModel):
    supplier_view_id: str | None = None
    entity_id: str | None = None
    supplier_tax_id: str | None = None
    supplier_name: str
    awards_count: int = 0
    amount_uyu: float | None = None
    share_amount_pct: float | None = None
    share_count_pct: float | None = None
    latest_award_at: datetime | None = None
    latest_source_url: str | None = None


class ProductCompetitorConcentrationSummary(BaseModel):
    level: str
    metric_basis: str
    total_awards_considered: int = 0
    total_amount_uyu: float | None = None
    supplier_count: int = 0
    top_1_share: float | None = None
    top_3_share: float | None = None
    top_5_share: float | None = None


class ProductCompetitorConcentrationCoverage(BaseModel):
    status: str
    window_months: int
    organization_filter_applied: bool = False
    amount_coverage_ratio: float = 0.0
    awards_with_amount: int = 0
    awards_without_amount: int = 0


class ProductCompetitorConcentrationActions(BaseModel):
    product_href: str | None = None
    graph_href: str | None = None


class ProductCompetitorConcentrationResponse(BaseModel):
    meta: dict[str, str | int | None]
    concentration_summary: ProductCompetitorConcentrationSummary
    top_suppliers: list[ProductCompetitorConcentrationTopSupplierItem] = Field(default_factory=list)
    coverage: ProductCompetitorConcentrationCoverage
    warnings: list[str] = Field(default_factory=list)
    disclaimers: list[str] = Field(default_factory=list)
    actions: ProductCompetitorConcentrationActions


class ProductTaxonomyNode(BaseModel):
    id: str
    code: str
    label: str
    parent_id: str | None = None
    children_count: int = 0


class ProductTaxonomyTreeResponse(BaseModel):
    nodes: list[ProductTaxonomyNode] = Field(default_factory=list)


class ProductDocumentQuestionRequest(BaseModel):
    question: str = Field(min_length=3)


class ProductDocumentEvidenceItem(BaseModel):
    snippet: str
    page: int
    confidence: float
    evidence_rank: int | None = None
    retrieval_score: float | None = None
    match_signals: list[str] = Field(default_factory=list)
    segment_source: str | None = None
    section_label: str | None = None
    evidence_type: str | None = None
    segment_id: str | None = None
    segment_type: str | None = None
    page_from: int | None = None
    page_to: int | None = None
    grounding_group_id: str | None = None
    page_window: str | None = None
    section_confidence: float | None = None
    grounding_reason: str | None = None
    support_span: int | None = None


class ProductDocumentAskResponse(BaseModel):
    answer: str
    evidence: list[ProductDocumentEvidenceItem] = Field(default_factory=list)
    insufficient_evidence_reason: str | None = None


class ProductDocumentKeyFactItem(BaseModel):
    fact: str
    snippet: str
    confidence: float
    evidence_rank: int | None = None
    retrieval_score: float | None = None
    match_signals: list[str] = Field(default_factory=list)
    segment_source: str | None = None
    section_label: str | None = None
    evidence_type: str | None = None
    segment_id: str | None = None
    segment_type: str | None = None
    page_from: int | None = None
    page_to: int | None = None
    grounding_group_id: str | None = None
    page_window: str | None = None
    section_confidence: float | None = None
    grounding_reason: str | None = None
    support_span: int | None = None


class ProductDocumentSummaryResponse(BaseModel):
    summary: str
    key_facts: list[ProductDocumentKeyFactItem] = Field(default_factory=list)
    insufficient_evidence_reason: str | None = None


class ProductSavedSearchFilter(BaseModel):
    org_id: str | None = None
    procurement_type: str | None = None
    date_from: date | None = None
    date_to: date | None = None
    status: str | None = None
    q: str | None = None


class ProductAlertProfileCreateRequest(BaseModel):
    name: str
    filter_config: ProductSavedSearchFilter
    notify_on_new: bool = True
    frequency: str = "daily"
    channels: list[str] = Field(default_factory=lambda: ["inbox"])
    active: bool = True


class ProductAlertProfileItem(BaseModel):
    id: str
    saved_search_id: str
    workspace_id: str
    name: str
    filter_config: ProductSavedSearchFilter
    notify_on_new: bool = True
    frequency: str
    channels: list[str] = Field(default_factory=list)
    active: bool = True
    match_count: int = 0
    created_at: datetime | None = None
    updated_at: datetime | None = None


class ProductAlertProfileListResponse(BaseModel):
    items: list[ProductAlertProfileItem] = Field(default_factory=list)


class ProductWatchCreateRequest(BaseModel):
    tender_id: str
    active: bool = True


class ProductWatchItem(BaseModel):
    id: str
    workspace_id: str
    tender_id: str
    tender_title: str | None = None
    active: bool = True
    created_at: datetime | None = None


class ProductWatchListResponse(BaseModel):
    items: list[ProductWatchItem] = Field(default_factory=list)


class ProductAlertPreviewRequest(BaseModel):
    filter_config: ProductSavedSearchFilter


class ProductAlertPreviewResponse(BaseModel):
    match_count: int
