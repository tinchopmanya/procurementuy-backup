from pydantic import BaseModel, Field


class ObservableCoverageSummary(BaseModel):
    coverage: str
    sources_available: list[str] = Field(default_factory=list)
    sources_missing: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class ObservableWarning(BaseModel):
    message: str
    code: str | None = None


class ObservableDisclaimer(BaseModel):
    message: str


class ObservableAction(BaseModel):
    key: str
    label: str
    href: str


class ObservableEvidenceReference(BaseModel):
    source_label: str | None = None
    snippet: str | None = None
    page_from: int | None = None
    page_to: int | None = None
    href: str | None = None


class ObservableSignal(BaseModel):
    code: str
    label: str
    summary: str
    severity: str | None = None
    evidence: ObservableEvidenceReference | None = None


class ObservableInsightBlock(BaseModel):
    key: str
    title: str
    confidence: str | None = None
    coverage: str | None = None
    summary: str | None = None
    notes: list[str] = Field(default_factory=list)
    signals: list[ObservableSignal] = Field(default_factory=list)


class ObservableDeepLink(BaseModel):
    key: str
    label: str
    href: str


class ObservableIntelligenceOverview(BaseModel):
    summary: str
    confidence_level: str
    notes: list[str] = Field(default_factory=list)
    coverage: ObservableCoverageSummary
    warnings: list[ObservableWarning] = Field(default_factory=list)
    disclaimers: list[ObservableDisclaimer] = Field(default_factory=list)
    actions: list[ObservableAction] = Field(default_factory=list)
    deep_links: list[ObservableDeepLink] = Field(default_factory=list)
    blocks: list[ObservableInsightBlock] = Field(default_factory=list)


class ObservableIntelligenceAdapterPreview(BaseModel):
    vertical: str
    context_type: str
    context_key: str
    context_label: str | None = None
    overview: ObservableIntelligenceOverview
