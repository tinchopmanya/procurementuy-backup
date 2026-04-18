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


class ProductAwardPriceBenchmarkMeta(BaseModel):
    generated_at: datetime
    currency: str = "UYU"
    benchmark_scope: str
    window_months: int
    context_label: str
    tender_id: str
    organization_name: str | None = None
    comparison_key: str | None = None


class ProductAwardPriceBenchmarkSummary(BaseModel):
    sample_size: int = 0
    reference_award_price: float | None = None
    min_price: float | None = None
    median_price: float | None = None
    max_price: float | None = None
    reference_supplier: str | None = None
    reference_organization: str | None = None
    data_quality: str
    comparability: str


class ProductAwardPriceBenchmarkSeriesItem(BaseModel):
    date: datetime | None = None
    award_price: float
    supplier: str | None = None
    organization: str | None = None
    ocid: str | None = None
    source_url: str | None = None


class ProductAwardPriceBenchmarkCoverage(BaseModel):
    coverage: str
    comparability: str
    sample_size: int = 0
    same_organization_matches: int = 0
    notes: list[str] = Field(default_factory=list)


class ProductAwardPriceBenchmarkActions(BaseModel):
    product_v2_href: str | None = None
    supplier_v2_href: str | None = None


class ProductAwardPriceBenchmarkResponse(BaseModel):
    meta: ProductAwardPriceBenchmarkMeta
    benchmark_summary: ProductAwardPriceBenchmarkSummary
    historical_series: list[ProductAwardPriceBenchmarkSeriesItem] = Field(default_factory=list)
    coverage: ProductAwardPriceBenchmarkCoverage
    warnings: list[str] = Field(default_factory=list)
    actions: ProductAwardPriceBenchmarkActions


class ProductImportCostEstimatorMeta(BaseModel):
    generated_at: datetime
    proxy_scope: str
    tender_id: str
    context_label: str
    organization_name: str | None = None
    matching_basis: str
    currency: str = "USD"


class ProductImportCostProxySummary(BaseModel):
    sample_size: int = 0
    min_reference_value: float | None = None
    median_reference_value: float | None = None
    average_reference_value: float | None = None
    max_reference_value: float | None = None
    confidence: str
    matching_strength: str
    unit_label: str = "unit_price_proxy"
    origin_countries: list[str] = Field(default_factory=list)
    ncm_codes: list[str] = Field(default_factory=list)


class ProductImportObservedContext(BaseModel):
    item_label: str
    ncm_codes: list[str] = Field(default_factory=list)
    origin_countries: list[str] = Field(default_factory=list)
    incoterms: list[str] = Field(default_factory=list)
    matched_terms: list[str] = Field(default_factory=list)
    documents_considered: int = 0
    evidence_count: int = 0


class ProductImportReferenceSeriesItem(BaseModel):
    observed_at: datetime | None = None
    reference_value: float
    currency: str = "USD"
    incoterm: str | None = None
    origin_country: str | None = None
    document_id: str | None = None
    page: int | None = None
    snippet: str | None = None
    source_type: str | None = None
    source_url: str | None = None


class ProductImportCostCoverage(BaseModel):
    coverage: str
    matching_strength: str
    documents_considered: int = 0
    parsed_documents: int = 0
    matched_evidence_count: int = 0
    notes: list[str] = Field(default_factory=list)


class ProductImportCostActions(BaseModel):
    product_v2_href: str | None = None
    award_price_benchmark_href: str | None = None


class ProductImportCostEstimatorResponse(BaseModel):
    meta: ProductImportCostEstimatorMeta
    cost_proxy_summary: ProductImportCostProxySummary
    observed_import_context: ProductImportObservedContext
    reference_series: list[ProductImportReferenceSeriesItem] = Field(default_factory=list)
    coverage: ProductImportCostCoverage
    warnings: list[str] = Field(default_factory=list)
    disclaimers: list[str] = Field(default_factory=list)
    actions: ProductImportCostActions


class ProductPricingIntelligenceMeta(BaseModel):
    generated_at: datetime
    tender_id: str
    context_label: str
    organization_name: str | None = None
    window_months: int
    sources_used: list[str] = Field(default_factory=list)


class ProductPricingSummary(BaseModel):
    confidence: str
    sample_size: int = 0
    benchmark_min_price: float | None = None
    benchmark_median_price: float | None = None
    benchmark_max_price: float | None = None
    benchmark_currency: str = "UYU"
    import_proxy_min_value: float | None = None
    import_proxy_median_value: float | None = None
    import_proxy_max_value: float | None = None
    import_proxy_currency: str = "USD"
    comparability: str
    notes: list[str] = Field(default_factory=list)


class ProductPricingBenchmarkContext(BaseModel):
    coverage: str
    sample_size: int = 0
    same_organization_matches: int = 0
    reference_award_price: float | None = None
    currency: str = "UYU"
    warnings: list[str] = Field(default_factory=list)


class ProductPricingConcentrationTopSupplier(BaseModel):
    supplier: str
    awards_count: int = 0
    amount_uyu: float | None = None
    share_amount_pct: float = 0.0
    share_count_pct: float = 0.0


class ProductPricingConcentrationContext(BaseModel):
    coverage: str
    sample_size: int = 0
    supplier_count: int = 0
    top_1_share: float = 0.0
    top_3_share: float = 0.0
    notes: list[str] = Field(default_factory=list)
    top_suppliers: list[ProductPricingConcentrationTopSupplier] = Field(default_factory=list)


class ProductPricingImportCostContext(BaseModel):
    coverage: str
    sample_size: int = 0
    currency: str = "USD"
    origin_countries: list[str] = Field(default_factory=list)
    ncm_codes: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class ProductPricingCoverage(BaseModel):
    coverage: str
    sources_available: list[str] = Field(default_factory=list)
    sources_missing: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class ProductPricingActions(BaseModel):
    product_v2_href: str | None = None
    award_price_benchmark_href: str | None = None
    import_cost_estimator_href: str | None = None


class ProductPricingIntelligenceResponse(BaseModel):
    meta: ProductPricingIntelligenceMeta
    pricing_summary: ProductPricingSummary
    benchmark_context: ProductPricingBenchmarkContext
    concentration_context: ProductPricingConcentrationContext
    import_cost_context: ProductPricingImportCostContext
    coverage: ProductPricingCoverage
    warnings: list[str] = Field(default_factory=list)
    disclaimers: list[str] = Field(default_factory=list)
    actions: ProductPricingActions


class ProductRiskRadarTraceability(BaseModel):
    reason_codes: list[str] = Field(default_factory=list)
    best_snippet: str | None = None
    source_label: str | None = None
    page_from: int | None = None


class ProductRiskRadarItem(BaseModel):
    tender_id: str
    tender_title: str
    org_name: str | None = None
    published_at: datetime | None = None
    deadline_at: datetime | None = None
    risk_score: int = 0
    primary_risk_type: str
    severity: str
    coverage_status: str
    traceability: ProductRiskRadarTraceability
    warnings: list[str] = Field(default_factory=list)


class ProductRiskRadarResponse(BaseModel):
    fetched_at: datetime
    items: list[ProductRiskRadarItem] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    disclaimers: list[str] = Field(default_factory=list)


class ProductCompetitorConcentrationMeta(BaseModel):
    generated_at: datetime
    analysis_period: str
    category: str
    organization_scope: str


class ProductCompetitorConcentrationSummary(BaseModel):
    concentration_level: str
    recurring_winner: str | None = None
    recurring_winner_share: float = 0.0
    recurring_winner_wins: int = 0
    total_awards_analyzed: int = 0
    data_strength: str


class ProductCompetitorRankingItem(BaseModel):
    supplier_name: str
    wins: int = 0
    share: float = 0.0
    last_award_at: datetime | None = None
    dominance_signal: str


class ProductDependencyHotspotItem(BaseModel):
    organization: str
    category: str
    top_supplier: str
    top_supplier_share: float = 0.0
    warning: str


class ProductCompetitorProductReading(BaseModel):
    historical_fact: str
    interpretative_signal: str
    commercial_warning: str


class ProductCompetitorConcentrationResponse(BaseModel):
    meta: ProductCompetitorConcentrationMeta
    concentration_summary: ProductCompetitorConcentrationSummary
    competitor_ranking: list[ProductCompetitorRankingItem] = Field(default_factory=list)
    dependency_hotspots: list[ProductDependencyHotspotItem] = Field(default_factory=list)
    product_reading: ProductCompetitorProductReading
    commercial_warnings: list[str] = Field(default_factory=list)
    disclaimers: list[str] = Field(default_factory=list)


class ProductIntelligenceOverviewMeta(BaseModel):
    generated_at: datetime
    tender_id: str
    organization_name: str | None = None
    window_months: int
    context_label: str
    sources_used: list[str] = Field(default_factory=list)


class ProductIntelligenceOverviewOpportunity(BaseModel):
    confidence: str
    summary: str
    notes: list[str] = Field(default_factory=list)


class ProductIntelligenceOverviewPricing(BaseModel):
    confidence: str
    reference_range_min: float | None = None
    reference_range_median: float | None = None
    reference_range_max: float | None = None
    currency: str = "UYU"
    sample_size: int = 0
    notes: list[str] = Field(default_factory=list)


class ProductIntelligenceOverviewBenchmark(BaseModel):
    coverage: str
    sample_size: int = 0
    median_price: float | None = None
    currency: str = "UYU"
    notes: list[str] = Field(default_factory=list)


class ProductIntelligenceOverviewRisk(BaseModel):
    coverage: str
    level: str
    key_signals: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class ProductIntelligenceOverviewConcentration(BaseModel):
    coverage: str
    level: str
    top_1_share: float = 0.0
    top_3_share: float = 0.0
    supplier_count: int = 0
    notes: list[str] = Field(default_factory=list)


class ProductIntelligenceOverviewImportCost(BaseModel):
    coverage: str
    confidence: str
    reference_min: float | None = None
    reference_median: float | None = None
    reference_max: float | None = None
    currency: str = "USD"
    sample_size: int = 0
    notes: list[str] = Field(default_factory=list)


class ProductIntelligenceOverviewCoverage(BaseModel):
    coverage: str
    sources_available: list[str] = Field(default_factory=list)
    sources_missing: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class ProductIntelligenceOverviewActions(BaseModel):
    product_v2_href: str | None = None
    graph_v1_href: str | None = None


class ProductIntelligenceOverviewDeepLinks(BaseModel):
    pricing_intelligence_href: str | None = None
    award_price_benchmark_href: str | None = None
    risk_radar_href: str | None = None
    competitor_concentration_href: str | None = None
    import_cost_estimator_href: str | None = None


class ProductIntelligenceOverviewResponse(BaseModel):
    meta: ProductIntelligenceOverviewMeta
    opportunity_overview: ProductIntelligenceOverviewOpportunity
    pricing_intelligence: ProductIntelligenceOverviewPricing
    award_price_benchmark: ProductIntelligenceOverviewBenchmark
    risk_radar: ProductIntelligenceOverviewRisk
    competitor_concentration: ProductIntelligenceOverviewConcentration
    import_cost_proxy: ProductIntelligenceOverviewImportCost
    coverage: ProductIntelligenceOverviewCoverage
    warnings: list[str] = Field(default_factory=list)
    disclaimers: list[str] = Field(default_factory=list)
    actions: ProductIntelligenceOverviewActions
    deep_links: ProductIntelligenceOverviewDeepLinks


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
