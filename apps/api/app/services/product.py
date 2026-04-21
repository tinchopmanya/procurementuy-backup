from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta
import re
import statistics
import uuid

from sqlalchemy import and_, case, func, or_, select

from app.schemas.product import (
    ProductAwardPriceBenchmarkActions,
    ProductAwardPriceBenchmarkCoverage,
    ProductAwardPriceBenchmarkMeta,
    ProductAwardPriceBenchmarkResponse,
    ProductAwardPriceBenchmarkSeriesItem,
    ProductAwardPriceBenchmarkSummary,
    ProductCodeLabelOption,
    ProductCompetitorConcentrationMeta,
    ProductCompetitorConcentrationResponse,
    ProductCompetitorConcentrationSummary,
    ProductCompetitorProductReading,
    ProductCompetitorRankingItem,
    ProductDependencyHotspotItem,
    ProductDocumentAskResponse,
    ProductDocumentEvidenceItem,
    ProductDocumentKeyFactItem,
    ProductDocumentSummaryResponse,
    ProductFilterOption,
    ProductFilterOptionsResponse,
    ProductImportCostActions,
    ProductImportCostCoverage,
    ProductImportCostEstimatorMeta,
    ProductImportCostEstimatorResponse,
    ProductImportCostProxySummary,
    ProductImportObservedContext,
    ProductImportReferenceSeriesItem,
    ProductIntelligenceOverviewActions,
    ProductIntelligenceOverviewBenchmark,
    ProductIntelligenceOverviewConcentration,
    ProductIntelligenceOverviewCoverage,
    ProductIntelligenceOverviewDeepLinks,
    ProductIntelligenceOverviewImportCost,
    ProductIntelligenceOverviewMeta,
    ProductIntelligenceOverviewOpportunity,
    ProductIntelligenceOverviewPricing,
    ProductIntelligenceOverviewResponse,
    ProductIntelligenceOverviewRisk,
    ProductPricingActions,
    ProductPricingBenchmarkContext,
    ProductPricingConcentrationContext,
    ProductPricingConcentrationTopSupplier,
    ProductPricingCoverage,
    ProductPricingImportCostContext,
    ProductPricingIntelligenceMeta,
    ProductPricingIntelligenceResponse,
    ProductPricingSummary,
    ProductRiskRadarItem,
    ProductRiskRadarResponse,
    ProductRiskRadarTraceability,
    ProductSupplierEvidenceSummary,
    ProductSupplierProfileResponse,
    ProductSupplierRecentAwardItem,
    ProductSupplierRegistrationStatus,
    ProductSupplierRegistrations,
    ProductSupplierTopOrgItem,
    ProductSupplierTopRubroItem,
    ProductTaxonomyNode,
    ProductTaxonomyTreeResponse,
    ProductTenderCoverageSummary,
    ProductTenderDecisionSummary,
    ProductTenderDetailResponse,
    ProductTenderDocumentItem,
    ProductTenderKeyDocumentEvidence,
    ProductTenderKeyDocumentItem,
    ProductTenderKeyFactItem,
    ProductTenderListItem,
    ProductTenderListQuery,
    ProductTenderListResponse,
    ProductTenderNextStep,
    ProductTenderScore,
    ProductTenderSupplierSnapshot,
    ProductTenderSupplierSummary,
)
from app.schemas.observable_intelligence import ObservableIntelligenceOverview, ObservableSignal
from app.services.observable_intelligence import ObservableIntelligenceBuilder
from app.services.observable_intelligence_language import ObservableIntelligenceLanguage
from app.services.observable_intelligence_notes import ObservableIntelligenceNotes
from app.services.observable_intelligence_summary import ObservableIntelligenceSummaryBuilder
from app.services.supplier import SupplierQueryService, collect_tender_enrichment_map
from app.services.workspace import WorkspaceContext
from procurement_db.models import Document, DocumentPageText, DocumentSegment, ExtractedFact, SupplierAwardHistory, Tender, TenderScore


SUMMARY_FACT_LABELS = {
    "organismo": "Organismo",
    "award_supplier_name": "Proveedor detectado",
    "award_supplier_tax_id": "RUT detectado",
    "supplier_name": "Proveedor mencionado",
    "supplier_tax_id": "RUT mencionado",
    "amount_reference": "Monto referenciado",
    "opening_date": "Fecha relevante",
    "deadline": "Fecha relevante",
    "guarantee_amount": "Garantia requerida",
    "guarantee_type": "Garantia requerida",
    "penalty_clause": "Multa o penalidad",
    "payment_term": "Condicion de pago",
    "evaluation_criterion": "Criterio relevante",
}

QUESTION_STOP_WORDS = {
    "a",
    "al",
    "ante",
    "con",
    "cual",
    "cuales",
    "cuando",
    "cuanto",
    "cuantos",
    "de",
    "del",
    "el",
    "en",
    "es",
    "esta",
    "este",
    "hay",
    "la",
    "las",
    "los",
    "me",
    "para",
    "por",
    "que",
    "se",
    "sin",
    "sobre",
    "su",
    "sus",
    "un",
    "una",
    "y",
}

HEADING_PREFIXES = (
    "seccion",
    "section",
    "capitulo",
    "capítulo",
    "clausula",
    "cláusula",
    "anexo",
    "objeto",
    "definiciones",
    "condiciones",
    "especificaciones",
    "plazo",
    "garantia",
    "garantía",
    "precio",
    "forma de pago",
    "adjudicacion",
    "adjudicación",
    "proveedor",
    "organismo",
)

GENERIC_SNIPPET_TERMS = (
    "pagina",
    "página",
    "licitacion",
    "licitación",
    "departamento",
    "seccion i",
    "sección i",
    "condiciones particulares",
)

AWARD_BENCHMARK_STOP_WORDS = {
    "a",
    "adjudicacion",
    "adjudicaciones",
    "adquisicion",
    "compra",
    "compras",
    "con",
    "de",
    "del",
    "el",
    "equipamiento",
    "la",
    "las",
    "los",
    "para",
    "por",
    "provision",
    "servicio",
    "servicios",
    "suministro",
    "y",
}

IMPORT_CONTEXT_COUNTRIES = {
    "alemania": "Alemania",
    "argentina": "Argentina",
    "brasil": "Brasil",
    "china": "China",
    "corea": "Corea",
    "españa": "España",
    "espana": "España",
    "estados unidos": "Estados Unidos",
    "india": "India",
    "italia": "Italia",
    "mexico": "México",
    "méxico": "México",
    "turquia": "Turquía",
    "turquía": "Turquía",
    "uruguay": "Uruguay",
}
IMPORT_CONTEXT_INCOTERMS = ("FOB", "CIF", "CFR", "EXW", "DDP")
IMPORT_CONTEXT_KEYWORDS = (
    "aduana",
    "importacion",
    "importación",
    "importado",
    "importar",
    "ncm",
    "origen",
    "fob",
    "cif",
)
IMPORT_NCM_PATTERN = re.compile(r"\b(\d{4}[.\-]?\d{2}[.\-]?\d{2})\b")
IMPORT_USD_PATTERNS = (
    re.compile(r"\b(?:usd|u\$s|us\$)\s*([\d\.,]+)", re.IGNORECASE),
    re.compile(r"([\d\.,]+)\s*(?:usd|u\$s|us\$)\b", re.IGNORECASE),
)


@dataclass(slots=True)
class _DocumentEvidenceCandidate:
    snippet: str
    page: int
    confidence: float
    search_text: str
    source_kind: str
    segment_source: str
    segment_id: str | None = None
    page_to: int | None = None
    fact_name: str | None = None
    fact_value: str | None = None
    lexical_score: float = 0.0
    retrieval_score: float = 0.0
    match_signals: tuple[str, ...] = ()
    section_label: str | None = None
    section_confidence: float = 0.0
    heading_hint: str | None = None
    evidence_type: str | None = None
    segment_type: str | None = None
    generic_penalty: float = 0.0
    structural_score: float = 0.0
    grounding_group_id: str | None = None
    page_window: str | None = None
    grounding_reason: str | None = None
    support_span: int = 1


@dataclass(slots=True)
class _AwardBenchmarkCandidate:
    row: SupplierAwardHistory
    same_organization: bool
    overlap_count: int


@dataclass(slots=True)
class _ImportCostReferenceCandidate:
    reference_value: float
    currency: str
    incoterm: str | None
    origin_country: str | None
    document_id: str
    page: int | None
    snippet: str
    source_type: str
    observed_at: datetime | None
    source_url: str | None


class ProductTenderQueryService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager
        self._supplier_query_service = SupplierQueryService(session_manager)

    def list_tenders(
        self,
        query: ProductTenderListQuery,
        workspace_context: WorkspaceContext,
    ) -> ProductTenderListResponse:
        page = max(1, query.page)
        per_page = max(1, min(query.per_page, 100))
        offset = (page - 1) * per_page

        stmt, org_name_expr, _docs_count_expr = self.build_list_stmt(query, workspace_context)

        with self._session_manager.session() as session:
            total = session.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
            rows = session.execute(
                stmt.order_by(Tender.published_at.desc(), Tender.created_at.desc()).offset(offset).limit(per_page)
            ).all()

        items = [
            ProductTenderListItem(
                id=row.external_id,
                title=row.title,
                org_id=row.org_name,
                org_name=row.org_name,
                procurement_type=row.procurement_type,
                published_at=row.published_at,
                deadline=row.deadline,
                score_bucket=row.score_bucket,
                docs_count=int(row.docs_count or 0),
                status=row.status,
            )
            for row in rows
        ]
        return ProductTenderListResponse(items=items, total=total, page=page, per_page=per_page)

    def build_list_stmt(self, query: ProductTenderListQuery, workspace_context: WorkspaceContext):
        del workspace_context
        org_name_expr = self._organization_name_subquery()
        docs_count_expr = self._documents_count_subquery()
        stmt = (
            select(
                Tender.external_id.label("external_id"),
                Tender.title.label("title"),
                Tender.procurement_method.label("procurement_type"),
                Tender.published_at.label("published_at"),
                Tender.closing_at.label("deadline"),
                Tender.status.label("status"),
                org_name_expr.label("org_name"),
                docs_count_expr.label("docs_count"),
                TenderScore.opportunity_bucket.label("score_bucket"),
            )
            .select_from(Tender)
            .outerjoin(TenderScore, TenderScore.tender_id == Tender.id)
        )
        stmt = self._apply_list_filters(stmt, query, org_name_expr)
        return stmt, org_name_expr, docs_count_expr

    def get_tender(
        self,
        tender_id_or_external_id: str,
        workspace_context: WorkspaceContext,
    ) -> ProductTenderDetailResponse:
        del workspace_context
        with self._session_manager.session() as session:
            tender = self._get_tender(session, tender_id_or_external_id)
            organization_name = self._load_organization_name(session, tender.id)
            score = session.scalar(select(TenderScore).where(TenderScore.tender_id == tender.id))
            enrichment = collect_tender_enrichment_map(session, [tender.id], allow_text_resolution=True).get(tender.id, {})
            page_counts = {
                document_id: int(pages or 0)
                for document_id, pages in session.execute(
                    select(DocumentPageText.document_id, func.max(DocumentPageText.page_number))
                    .join(Document, Document.id == DocumentPageText.document_id)
                    .where(Document.tender_id == tender.id)
                    .group_by(DocumentPageText.document_id)
                ).all()
            }
            fact_stats = {
                document_id: {
                    "evidence_count": int(evidence_count or 0),
                    "snippet_available": bool(snippet_available),
                }
                for document_id, evidence_count, snippet_available in session.execute(
                    select(
                        ExtractedFact.document_id,
                        func.count(ExtractedFact.id),
                        func.max(
                            case(
                                (
                                    and_(
                                        ExtractedFact.source_snippet.is_not(None),
                                        ExtractedFact.source_snippet != "",
                                    ),
                                    1,
                                ),
                                else_=0,
                            )
                        ),
                    )
                    .join(Document, Document.id == ExtractedFact.document_id)
                    .where(Document.tender_id == tender.id)
                    .group_by(ExtractedFact.document_id)
                ).all()
            }
            segment_counts = {
                document_id: int(segment_count or 0)
                for document_id, segment_count in session.execute(
                    select(DocumentSegment.document_id, func.count(DocumentSegment.id))
                    .join(Document, Document.id == DocumentSegment.document_id)
                    .where(Document.tender_id == tender.id)
                    .group_by(DocumentSegment.document_id)
                ).all()
            }
            documents = session.scalars(
                select(Document)
                .where(Document.tender_id == tender.id)
                .order_by(Document.downloaded_at.desc(), Document.created_at.desc())
            ).all()
            supplier_summary = self._build_tender_supplier_summary(enrichment)
            supplier_snapshot = self._build_tender_supplier_snapshot(supplier_summary)
            coverage_summary = self._build_tender_coverage_summary(
                documents=documents,
                supplier_summary=supplier_summary,
                evidence_snapshot_id=tender.source_snapshot_id,
            )
            decision_summary = self._build_tender_decision_summary(
                tender=tender,
                score=score,
                coverage_summary=coverage_summary,
                supplier_summary=supplier_summary,
            )
            next_steps = self._build_tender_next_steps(tender, documents, supplier_summary, coverage_summary)
            key_documents = self._build_tender_key_documents(
                session=session,
                documents=documents,
                page_counts=page_counts,
                fact_stats=fact_stats,
                segment_counts=segment_counts,
            )
            key_facts = self._build_tender_key_facts(
                session=session,
                documents=documents,
                tender_external_id=tender.external_id,
            )

        return ProductTenderDetailResponse(
            id=tender.external_id,
            title=tender.title,
            org_name=organization_name,
            org_id=organization_name,
            procurement_type=tender.procurement_method,
            published_at=tender.published_at,
            deadline=tender.closing_at,
            score=ProductTenderScore(
                opportunity=score.opportunity_score if score else None,
                risk=score.risk_score if score else None,
                bucket=score.opportunity_bucket if score else None,
            ),
            documents=[
                ProductTenderDocumentItem(
                    id=str(document.id),
                    filename=document.file_name,
                    pages=page_counts.get(document.id, 0),
                    parsed=document.text_extraction_status in {"completed", "completed_partial"},
                    title=document.title,
                    document_type=document.document_type,
                )
                for document in documents
            ],
            source_url=None,
            evidence_snapshot_id=str(tender.source_snapshot_id) if tender.source_snapshot_id else None,
            supplier_summary=supplier_summary,
            decision_summary=decision_summary,
            coverage_summary=coverage_summary,
            supplier_snapshot=supplier_snapshot,
            key_facts=key_facts,
            key_documents=key_documents,
            next_steps=next_steps,
        )

    def get_document_summary(
        self,
        document_id: str,
        workspace_context: WorkspaceContext,
    ) -> ProductDocumentSummaryResponse:
        del workspace_context
        with self._session_manager.session() as session:
            document = self._get_document(session, document_id)
            evidence_candidates = self._load_document_evidence_candidates(session, document.id)

        ranked = self._rank_summary_candidates(evidence_candidates)
        if not ranked:
            return ProductDocumentSummaryResponse(
                summary="No hay evidencia suficiente en este documento para construir un resumen confiable.",
                key_facts=[],
                insufficient_evidence_reason="no_ranked_evidence",
            )

        key_facts = [
            ProductDocumentKeyFactItem(
                fact=self._key_fact_label(candidate),
                snippet=candidate.snippet,
                confidence=round(candidate.confidence, 3),
                evidence_rank=index + 1,
                retrieval_score=round(candidate.retrieval_score, 3),
                match_signals=list(candidate.match_signals),
                segment_source=candidate.segment_source,
                section_label=candidate.section_label,
                evidence_type=candidate.evidence_type,
                segment_id=candidate.segment_id,
                segment_type=candidate.segment_type,
                page_from=candidate.page,
                page_to=candidate.page_to or candidate.page,
                grounding_group_id=candidate.grounding_group_id,
                page_window=candidate.page_window,
                section_confidence=round(candidate.section_confidence, 3) if candidate.section_confidence else None,
                grounding_reason=candidate.grounding_reason,
                support_span=candidate.support_span,
            )
            for index, candidate in enumerate(ranked[:4])
        ]
        summary_bits = [self._summary_sentence(candidate) for candidate in ranked[:3]]
        return ProductDocumentSummaryResponse(
            summary=" ".join(bit for bit in summary_bits if bit),
            key_facts=key_facts,
            insufficient_evidence_reason=None,
        )

    def ask_document(
        self,
        document_id: str,
        question: str,
        workspace_context: WorkspaceContext,
    ) -> ProductDocumentAskResponse:
        del workspace_context
        with self._session_manager.session() as session:
            document = self._get_document(session, document_id)
            evidence_candidates = self._load_document_evidence_candidates(session, document.id)

        evidence = self._rank_question_candidates(question, evidence_candidates)
        if not evidence:
            return ProductDocumentAskResponse(
                answer="No hay evidencia suficiente en este documento para responder esa pregunta.",
                evidence=[],
                insufficient_evidence_reason="no_matching_evidence",
            )

        answer = self._build_answer(question, evidence)
        insufficient_reason = self._insufficient_reason_for_question_answer(answer, evidence)
        return ProductDocumentAskResponse(
            answer=answer,
            evidence=[
            ProductDocumentEvidenceItem(
                snippet=item.snippet,
                page=item.page,
                confidence=round(item.confidence, 3),
                evidence_rank=index + 1,
                retrieval_score=round(item.retrieval_score, 3),
                match_signals=list(item.match_signals),
                segment_source=item.segment_source,
                section_label=item.section_label,
                evidence_type=item.evidence_type,
                segment_id=item.segment_id,
                segment_type=item.segment_type,
                page_from=item.page,
                page_to=item.page_to or item.page,
                grounding_group_id=item.grounding_group_id,
                page_window=item.page_window,
                section_confidence=round(item.section_confidence, 3) if item.section_confidence else None,
                grounding_reason=item.grounding_reason,
                support_span=item.support_span,
                )
                for index, item in enumerate(evidence[:3])
            ],
            insufficient_evidence_reason=insufficient_reason,
        )

    def _insufficient_reason_for_question_answer(
        self,
        answer: str,
        evidence: list[_DocumentEvidenceCandidate],
    ) -> str | None:
        if answer != "No hay evidencia suficiente en este documento para responder esa pregunta.":
            return None
        if not evidence:
            return "no_matching_evidence"
        strongest = evidence[0]
        if strongest.generic_penalty >= 0.2:
            return "generic_or_noisy_evidence"
        if strongest.lexical_score <= 0:
            return "no_matching_evidence"
        if strongest.support_span <= 1 and strongest.source_kind != "fact":
            return "ungrounded_or_isolated_evidence"
        if strongest.segment_source == "document_page_text":
            return "only_page_fallback_available"
        return "weak_match"

    def get_filter_options(self, workspace_context: WorkspaceContext) -> ProductFilterOptionsResponse:
        del workspace_context
        org_name_expr = self._organization_name_subquery()
        with self._session_manager.session() as session:
            org_rows = session.execute(
                select(org_name_expr.label("org_name"))
                .select_from(Tender)
                .where(org_name_expr.is_not(None))
                .distinct()
                .order_by(org_name_expr.asc())
            ).all()
            procurement_types = session.execute(
                select(Tender.procurement_method)
                .where(Tender.procurement_method.is_not(None))
                .distinct()
                .order_by(Tender.procurement_method.asc())
            ).all()
            statuses = session.execute(select(Tender.status).distinct().order_by(Tender.status.asc())).all()

        return ProductFilterOptionsResponse(
            orgs=[ProductFilterOption(id=row.org_name, name=row.org_name) for row in org_rows if row.org_name],
            procurement_types=[
                ProductCodeLabelOption(code=row.procurement_method, label=row.procurement_method)
                for row in procurement_types
                if row.procurement_method
            ],
            statuses=[ProductCodeLabelOption(code=row.status, label=row.status) for row in statuses if row.status],
        )

    def get_supplier_profile(
        self,
        rut: str,
        workspace_context: WorkspaceContext,
    ) -> ProductSupplierProfileResponse:
        del workspace_context
        normalized_rut = self._normalize_rut(rut)
        if not normalized_rut:
            raise LookupError("supplier not found")

        supplier = self._supplier_query_service.get_supplier(normalized_rut)
        awards = self._supplier_query_service.list_supplier_awards(normalized_rut, limit=5, offset=0)
        evidence_summary = self._build_supplier_evidence_summary(supplier)

        return ProductSupplierProfileResponse(
            rut=supplier.tax_id,
            name=supplier.name,
            aliases=[],
            registrations=ProductSupplierRegistrations(
                rupe=ProductSupplierRegistrationStatus(
                    status=supplier.rupe_status or "not_available",
                    checked_at=supplier.rupe_updated_at,
                    note="Registro RUPE visible en contrato de producto." if supplier.rupe_status else "No hay snapshot RUPE visible para este supplier.",
                ),
                dgi=ProductSupplierRegistrationStatus(
                    status=supplier.dgi_cert_status or "not_available",
                    checked_at=supplier.dgi_checked_at,
                    note=supplier.dgi_status_note or "No hay consulta DGI visible para este supplier.",
                ),
                bcu=ProductSupplierRegistrationStatus(
                    status="not_available",
                    checked_at=None,
                    note="El contrato de producto todavia no expone validacion BCU supplier-grade.",
                ),
            ),
            awards_count=supplier.award_count,
            top_orgs=[
                ProductSupplierTopOrgItem(org_name=item.value, count=item.count)
                for item in supplier.frequent_organizations
                if item.value
            ],
            top_rubros=[
                ProductSupplierTopRubroItem(rubro=item.value, count=item.count)
                for item in supplier.frequent_categories
                if self._is_product_rubro(item.value)
            ],
            recent_awards=[
                ProductSupplierRecentAwardItem(
                    tender_id=award.tender_external_id or award.tender_id,
                    tender_title=award.tender_title,
                    org_name=award.organization_name,
                    published_at=award.published_at,
                    amount_uyu=award.amount_uyu,
                    amount_reference=award.amount_reference,
                    amount_currency=award.amount_currency,
                    source_type=award.source_type,
                    source_url=award.source_url or award.award_document_url,
                )
                for award in awards
            ],
            historical_amount_uyu=supplier.historical_amount_uyu,
            last_activity_at=supplier.last_activity_at,
            evidence_summary=evidence_summary,
        )

    def get_award_price_benchmark(
        self,
        tender_id_or_external_id: str,
        *,
        workspace_context: WorkspaceContext,
        organization_name: str | None = None,
        window_months: int = 24,
        supplier_tax_id: str | None = None,
        comparison_key: str | None = None,
    ) -> ProductAwardPriceBenchmarkResponse:
        del workspace_context
        with self._session_manager.session() as session:
            tender = self._get_tender(session, tender_id_or_external_id)
            resolved_organization_name = organization_name or self._load_organization_name(session, tender.id)
            return self._build_award_price_benchmark(
                session,
                tender=tender,
                organization_name=resolved_organization_name,
                window_months=window_months,
                supplier_tax_id=supplier_tax_id,
                comparison_key=comparison_key,
            )

    def get_import_cost_estimator(
        self,
        tender_id_or_external_id: str,
        *,
        workspace_context: WorkspaceContext,
    ) -> ProductImportCostEstimatorResponse:
        del workspace_context
        with self._session_manager.session() as session:
            tender = self._get_tender(session, tender_id_or_external_id)
            organization_name = self._load_organization_name(session, tender.id)
            documents = session.scalars(
                select(Document)
                .where(Document.tender_id == tender.id)
                .order_by(Document.downloaded_at.desc(), Document.created_at.desc())
            ).all()
            page_rows = session.execute(
                select(
                    Document.id.label("document_id"),
                    Document.downloaded_at.label("downloaded_at"),
                    Document.source_url.label("source_url"),
                    DocumentPageText.page_number.label("page_number"),
                    DocumentPageText.text_content.label("text_content"),
                )
                .join(DocumentPageText, DocumentPageText.document_id == Document.id)
                .where(Document.tender_id == tender.id)
                .order_by(Document.downloaded_at.desc(), DocumentPageText.page_number.asc())
            ).all()
            fact_rows = session.execute(
                select(
                    Document.id.label("document_id"),
                    Document.downloaded_at.label("downloaded_at"),
                    Document.source_url.label("source_url"),
                    ExtractedFact.page_from.label("page_from"),
                    ExtractedFact.source_snippet.label("source_snippet"),
                )
                .join(ExtractedFact, ExtractedFact.document_id == Document.id)
                .where(
                    Document.tender_id == tender.id,
                    ExtractedFact.source_snippet.is_not(None),
                    ExtractedFact.source_snippet != "",
                )
                .order_by(Document.downloaded_at.desc(), ExtractedFact.created_at.asc())
            ).all()
            return self._build_import_cost_estimator(
                tender=tender,
                organization_name=organization_name,
                documents=documents,
                page_rows=page_rows,
                fact_rows=fact_rows,
            )

    def get_pricing_intelligence(
        self,
        tender_id_or_external_id: str,
        *,
        workspace_context: WorkspaceContext,
        organization_name: str | None = None,
        window_months: int = 24,
    ) -> ProductPricingIntelligenceResponse:
        del workspace_context
        with self._session_manager.session() as session:
            tender = self._get_tender(session, tender_id_or_external_id)
            resolved_organization_name = organization_name or self._load_organization_name(session, tender.id)
            benchmark = self._build_award_price_benchmark(
                session,
                tender=tender,
                organization_name=resolved_organization_name,
                window_months=window_months,
                supplier_tax_id=None,
                comparison_key=None,
            )
            documents = session.scalars(
                select(Document)
                .where(Document.tender_id == tender.id)
                .order_by(Document.downloaded_at.desc(), Document.created_at.desc())
            ).all()
            page_rows = session.execute(
                select(
                    Document.id.label("document_id"),
                    Document.downloaded_at.label("downloaded_at"),
                    Document.source_url.label("source_url"),
                    DocumentPageText.page_number.label("page_number"),
                    DocumentPageText.text_content.label("text_content"),
                )
                .join(DocumentPageText, DocumentPageText.document_id == Document.id)
                .where(Document.tender_id == tender.id)
                .order_by(Document.downloaded_at.desc(), DocumentPageText.page_number.asc())
            ).all()
            fact_rows = session.execute(
                select(
                    Document.id.label("document_id"),
                    Document.downloaded_at.label("downloaded_at"),
                    Document.source_url.label("source_url"),
                    ExtractedFact.page_from.label("page_from"),
                    ExtractedFact.source_snippet.label("source_snippet"),
                )
                .join(ExtractedFact, ExtractedFact.document_id == Document.id)
                .where(
                    Document.tender_id == tender.id,
                    ExtractedFact.source_snippet.is_not(None),
                    ExtractedFact.source_snippet != "",
                )
                .order_by(Document.downloaded_at.desc(), ExtractedFact.created_at.asc())
            ).all()
            import_cost = self._build_import_cost_estimator(
                tender=tender,
                organization_name=resolved_organization_name,
                documents=documents,
                page_rows=page_rows,
                fact_rows=fact_rows,
            )
            return self._build_pricing_intelligence(
                tender=tender,
                organization_name=resolved_organization_name,
                window_months=window_months,
                benchmark=benchmark,
                import_cost=import_cost,
            )

    def get_intelligence_overview(
        self,
        tender_id_or_external_id: str,
        *,
        workspace_context: WorkspaceContext,
        organization_name: str | None = None,
        window_months: int = 24,
    ) -> ProductIntelligenceOverviewResponse:
        pricing = self.get_pricing_intelligence(
            tender_id_or_external_id,
            workspace_context=workspace_context,
            organization_name=organization_name,
            window_months=window_months,
        )
        tender_detail = self.get_tender(tender_id_or_external_id, workspace_context=workspace_context)
        return self._build_intelligence_overview(
            tender_detail=tender_detail,
            pricing=pricing,
            window_months=window_months,
        )

    def get_risk_radar(
        self,
        tender_id_or_external_id: str,
        *,
        workspace_context: WorkspaceContext,
    ) -> ProductRiskRadarResponse:
        detail = self.get_tender(tender_id_or_external_id, workspace_context=workspace_context)
        with self._session_manager.session() as session:
            tender = self._get_tender(session, tender_id_or_external_id)
            fact_rows = session.execute(
                select(
                    ExtractedFact.fact_name.label("fact_name"),
                    ExtractedFact.source_snippet.label("source_snippet"),
                    ExtractedFact.page_from.label("page_from"),
                    Document.title.label("document_title"),
                )
                .join(Document, Document.id == ExtractedFact.document_id)
                .where(
                    Document.tender_id == tender.id,
                    ExtractedFact.source_snippet.is_not(None),
                    ExtractedFact.source_snippet != "",
                )
                .order_by(ExtractedFact.confidence.desc(), ExtractedFact.created_at.asc())
            ).all()
        return self._build_risk_radar_response(detail, fact_rows=fact_rows)

    def get_competitor_concentration(
        self,
        tender_id_or_external_id: str,
        *,
        workspace_context: WorkspaceContext,
        organization_name: str | None = None,
        window_months: int = 24,
    ) -> ProductCompetitorConcentrationResponse:
        del workspace_context
        with self._session_manager.session() as session:
            tender = self._get_tender(session, tender_id_or_external_id)
            resolved_organization_name = organization_name or self._load_organization_name(session, tender.id)
            benchmark = self._build_award_price_benchmark(
                session,
                tender=tender,
                organization_name=resolved_organization_name,
                window_months=window_months,
                supplier_tax_id=None,
                comparison_key=None,
            )
            concentration = self._build_pricing_concentration_context(benchmark)
            return self._build_competitor_concentration_response(
                tender=tender,
                organization_name=resolved_organization_name,
                window_months=window_months,
                benchmark=benchmark,
                concentration=concentration,
            )

    def get_taxonomy_tree(
        self,
        taxonomy_type: str,
        workspace_context: WorkspaceContext,
    ) -> ProductTaxonomyTreeResponse:
        del workspace_context
        if taxonomy_type == "procurement_type":
            return self._get_procurement_type_taxonomy()
        if taxonomy_type == "org_hierarchy":
            return self._get_org_hierarchy_taxonomy()
        if taxonomy_type == "sice":
            return ProductTaxonomyTreeResponse(nodes=[])
        raise LookupError("taxonomy type not supported")

    def _get_document(self, session, document_id: str) -> Document:
        try:
            document_uuid = uuid.UUID(document_id)
        except ValueError as exc:
            raise LookupError("document not found") from exc
        document = session.scalar(select(Document).where(Document.id == document_uuid))
        if document is None:
            raise LookupError("document not found")
        return document

    def _load_document_evidence_candidates(
        self,
        session,
        document_id: uuid.UUID,
    ) -> list[_DocumentEvidenceCandidate]:
        document = session.scalar(select(Document).where(Document.id == document_id))
        document_metadata = document.metadata_json if document is not None else {}
        fact_rows = session.scalars(
            select(ExtractedFact)
            .where(ExtractedFact.document_id == document_id)
            .order_by(ExtractedFact.confidence.desc(), ExtractedFact.created_at.asc())
        ).all()
        segment_rows = session.scalars(
            select(DocumentSegment)
            .where(DocumentSegment.document_id == document_id)
            .order_by(DocumentSegment.page_from.asc(), DocumentSegment.segment_order.asc())
        ).all()
        page_rows = session.scalars(
            select(DocumentPageText)
            .where(DocumentPageText.document_id == document_id)
            .order_by(DocumentPageText.page_number.asc())
        ).all()

        candidates: list[_DocumentEvidenceCandidate] = []
        seen: set[tuple[str, int, str]] = set()
        for fact in fact_rows:
            snippet = self._normalize_snippet(fact.source_snippet)
            if not snippet:
                continue
            key = (snippet, fact.page_from, fact.fact_name)
            if key in seen:
                continue
            seen.add(key)
            search_text = " ".join(
                part
                for part in [
                    fact.fact_name,
                    fact.fact_value_text,
                    fact.fact_value,
                    snippet,
                ]
                if part
            )
            candidates.append(
                _DocumentEvidenceCandidate(
                    segment_source="extracted_fact",
                    segment_id=None,
                    snippet=snippet,
                    page=fact.page_from,
                    page_to=fact.page_to,
                    confidence=max(0.2, min(float(fact.confidence or 0), 1.0)),
                    search_text=search_text,
                    source_kind="fact",
                    fact_name=fact.fact_name,
                    fact_value=fact.fact_value_text or fact.fact_value,
                    section_label=self._guess_fact_section_label(fact.fact_name, snippet),
                    evidence_type="fact",
                    segment_type="fact",
                    generic_penalty=self._generic_penalty(snippet),
                    structural_score=0.55 if fact.fact_name in SUMMARY_FACT_LABELS else 0.3,
                )
            )

        if segment_rows:
            for segment in segment_rows:
                candidate = self._candidate_from_segment(segment)
                key = (candidate.snippet, candidate.page, candidate.source_kind)
                if key in seen:
                    continue
                seen.add(key)
                candidates.append(candidate)
        else:
            for page in page_rows:
                page_candidates = self._build_page_candidates(page, document_metadata)
                for candidate in page_candidates:
                    key = (candidate.snippet, candidate.page, candidate.source_kind)
                    if key in seen:
                        continue
                    seen.add(key)
                    candidates.append(candidate)
        return self._apply_grounding_groups(candidates)

    def _rank_summary_candidates(
        self,
        evidence_candidates: list[_DocumentEvidenceCandidate],
    ) -> list[_DocumentEvidenceCandidate]:
        def sort_key(candidate: _DocumentEvidenceCandidate) -> tuple[float, float, int]:
            score, signals = self._summary_hybrid_score(candidate)
            candidate.retrieval_score = score
            candidate.match_signals = signals
            return (score, candidate.confidence, -candidate.page)

        ranked = sorted(evidence_candidates, key=sort_key, reverse=True)
        return self._dedupe_by_snippet(ranked)

    def _rank_question_candidates(
        self,
        question: str,
        evidence_candidates: list[_DocumentEvidenceCandidate],
    ) -> list[_DocumentEvidenceCandidate]:
        terms = self._tokenize_question(question)
        question_text = self._normalize_for_search(question)
        if not terms:
            return self._rank_summary_candidates(evidence_candidates)[:1]

        ranked: list[_DocumentEvidenceCandidate] = []
        for candidate in evidence_candidates:
            haystack = self._normalize_for_search(candidate.search_text)
            overlap_terms = [term for term in terms if term in haystack]
            overlap = len(overlap_terms)
            if not overlap:
                continue
            candidate.lexical_score = self._question_overlap_score(question_text, candidate, overlap_terms, terms)
            candidate.retrieval_score, candidate.match_signals = self._question_hybrid_score(
                candidate,
                question_text,
                overlap_terms,
                terms,
            )
            ranked.append(candidate)

        ranked.sort(
            key=lambda item: (
                self._question_fact_preference(item, question_text),
                item.retrieval_score,
                0.2 if item.section_label and self._normalize_for_search(item.section_label) in question_text else 0.0,
                1.0 if item.source_kind == "fact" else 0.0,
                item.confidence - item.generic_penalty,
            ),
            reverse=True,
        )
        ranked = self._dedupe_by_snippet(ranked)
        if not ranked:
            return self._rank_summary_candidates(evidence_candidates)[:1]
        if ranked[0].retrieval_score < 0.48 and ranked[0].confidence < 0.85:
            return ranked[:1]
        return ranked[:3]

    def _build_answer(
        self,
        question: str,
        evidence: list[_DocumentEvidenceCandidate],
    ) -> str:
        strongest = evidence[0]
        if strongest.lexical_score <= 0:
            return "No hay evidencia suficiente en este documento para responder esa pregunta."
        if strongest.retrieval_score < 0.48 and strongest.confidence < 0.85:
            return "No hay evidencia suficiente en este documento para responder esa pregunta."
        if strongest.support_span <= 1 and strongest.source_kind != "fact" and strongest.retrieval_score < 1.15:
            return "No hay evidencia suficiente en este documento para responder esa pregunta."
        if strongest.source_kind in {"section", "page"} and not strongest.fact_value and strongest.lexical_score < 0.75:
            return "No hay evidencia suficiente en este documento para responder esa pregunta."
        if strongest.generic_penalty >= 0.2 and strongest.source_kind != "fact":
            return "No hay evidencia suficiente en este documento para responder esa pregunta."
        if strongest.source_kind == "fact" and strongest.fact_value:
            label = self._key_fact_label(strongest)
            return f"La mejor evidencia disponible indica {label.lower()}: {strongest.fact_value}."
        return f"La mejor evidencia disponible en este documento dice: {strongest.snippet}"

    def _key_fact_label(self, candidate: _DocumentEvidenceCandidate) -> str:
        if candidate.fact_name in SUMMARY_FACT_LABELS:
            return SUMMARY_FACT_LABELS[candidate.fact_name]
        if candidate.source_kind == "fact" and candidate.fact_name:
            return candidate.fact_name.replace("_", " ").strip().capitalize()
        return f"Pagina {candidate.page}"

    def _summary_sentence(self, candidate: _DocumentEvidenceCandidate) -> str:
        prefix = f"{candidate.section_label}: " if candidate.section_label else ""
        if candidate.source_kind == "fact" and candidate.fact_value:
            label = self._key_fact_label(candidate)
            return f"{prefix}{label}: {candidate.fact_value}."
        return f"{prefix}Pagina {candidate.page}: {candidate.snippet}"

    def _question_fact_preference(self, candidate: _DocumentEvidenceCandidate, question_text: str) -> float:
        if candidate.source_kind != "fact":
            return 0.0
        if ("rut" in question_text or "tax id" in question_text) and candidate.fact_name in {"award_supplier_tax_id", "supplier_tax_id"}:
            return 0.9
        if any(term in question_text for term in ("proveedor", "adjudicatario", "empresa", "nombre")) and candidate.fact_name in {"award_supplier_name", "supplier_name"}:
            return 0.8
        if "organismo" in question_text and candidate.fact_name == "organismo":
            return 0.8
        return 0.0

    def _question_overlap_score(
        self,
        question_text: str,
        candidate: _DocumentEvidenceCandidate,
        overlap_terms: list[str],
        all_terms: list[str],
    ) -> float:
        overlap_ratio = len(overlap_terms) / max(len(all_terms), 1)
        exact_phrase_bonus = 0.3 if any(len(term) > 4 and term in self._normalize_for_search(candidate.snippet) for term in overlap_terms) else 0.0
        section_bonus = 0.15 if candidate.section_label and self._normalize_for_search(candidate.section_label) in question_text else 0.0
        heading_bonus = 0.12 if candidate.source_kind == "section" else 0.0
        return max(0.0, overlap_ratio + exact_phrase_bonus + section_bonus + heading_bonus - candidate.generic_penalty)

    def _summary_hybrid_score(
        self,
        candidate: _DocumentEvidenceCandidate,
    ) -> tuple[float, tuple[str, ...]]:
        signals: list[str] = [f"source:{candidate.segment_source}"]
        score = candidate.confidence + candidate.structural_score - candidate.generic_penalty
        score += self._source_priority_bonus(candidate)
        score += self._grounding_bonus(candidate)
        if candidate.segment_source == "document_segment":
            signals.append("segment_priority")
        elif candidate.segment_source == "extracted_fact":
            signals.append("fact_priority")
        else:
            signals.append("page_fallback")
        if candidate.grounding_group_id:
            signals.append("grounded_group")
        if candidate.support_span > 1:
            signals.append("context_window")
        if candidate.section_confidence >= 0.7:
            signals.append("section_confident")

        if candidate.fact_name in SUMMARY_FACT_LABELS:
            score += 0.42
            signals.append("summary_fact")
        elif candidate.source_kind == "fact":
            score += 0.22
            signals.append("fact")

        if candidate.section_label:
            score += 0.14
            signals.append("section_label")

        if candidate.segment_type == "section_heading":
            score += 0.18
            signals.append("section_heading")
        elif candidate.segment_type == "page_segment":
            score += 0.1
            signals.append("page_segment")
        elif candidate.segment_type == "page_excerpt":
            score -= 0.04
            signals.append("page_excerpt")

        if candidate.page_to and candidate.page_to > candidate.page:
            score += 0.04
            signals.append("page_range")
        return (max(0.0, score), tuple(signals))

    def _question_hybrid_score(
        self,
        candidate: _DocumentEvidenceCandidate,
        question_text: str,
        overlap_terms: list[str],
        all_terms: list[str],
    ) -> tuple[float, tuple[str, ...]]:
        signals: list[str] = [f"source:{candidate.segment_source}", "lexical_overlap"]
        score = candidate.lexical_score + candidate.confidence + candidate.structural_score
        score += self._source_priority_bonus(candidate)
        score += self._grounding_bonus(candidate)

        if candidate.segment_source == "document_segment":
            signals.append("segment_priority")
        elif candidate.segment_source == "extracted_fact":
            signals.append("fact_priority")
        else:
            signals.append("page_fallback")
        if candidate.grounding_group_id:
            signals.append("grounded_group")
        if candidate.support_span > 1:
            signals.append("context_window")
        if candidate.section_confidence >= 0.7:
            signals.append("section_confident")

        fact_preference = self._question_fact_preference(candidate, question_text)
        if fact_preference:
            score += fact_preference
            signals.append("question_fact_match")

        if candidate.section_label and self._normalize_for_search(candidate.section_label) in question_text:
            score += 0.16
            signals.append("section_label_match")

        heading_match = candidate.heading_hint and self._normalize_for_search(candidate.heading_hint) in question_text
        if heading_match:
            score += 0.12
            signals.append("heading_match")

        overlap_ratio = len(overlap_terms) / max(len(all_terms), 1)
        if overlap_ratio >= 0.6:
            score += 0.2
            signals.append("strong_overlap")
        elif overlap_ratio >= 0.34:
            score += 0.08
            signals.append("partial_overlap")

        if candidate.segment_type == "section_heading":
            score += 0.14
            signals.append("section_heading")
        elif candidate.segment_type == "page_segment":
            score += 0.08
            signals.append("page_segment")
        elif candidate.segment_type == "page_excerpt":
            score -= 0.04
            signals.append("page_excerpt")

        if candidate.page_to and candidate.page_to > candidate.page and (candidate.page_to - candidate.page) <= 1:
            score += 0.05
            signals.append("tight_page_range")

        if candidate.generic_penalty >= 0.18:
            signals.append("generic_penalty")

        score -= candidate.generic_penalty
        return (max(0.0, score), tuple(signals))

    def _source_priority_bonus(self, candidate: _DocumentEvidenceCandidate) -> float:
        if candidate.segment_source == "document_segment":
            return 0.24
        if candidate.segment_source == "extracted_fact":
            return 0.16
        return 0.0

    def _grounding_bonus(self, candidate: _DocumentEvidenceCandidate) -> float:
        bonus = 0.0
        if candidate.grounding_group_id:
            bonus += 0.12
        if candidate.support_span > 1:
            bonus += min(0.18, 0.06 * (candidate.support_span - 1))
        if candidate.section_confidence:
            bonus += min(0.18, candidate.section_confidence * 0.18)
        if candidate.grounding_reason == "fact_with_local_support":
            bonus += 0.08
        elif candidate.grounding_reason == "section_window":
            bonus += 0.05
        return bonus

    def _apply_grounding_groups(
        self,
        candidates: list[_DocumentEvidenceCandidate],
    ) -> list[_DocumentEvidenceCandidate]:
        if not candidates:
            return candidates

        section_candidates = [
            candidate
            for candidate in candidates
            if candidate.section_label and candidate.segment_source in {"document_segment", "document_page_text"}
        ]
        section_candidates.sort(key=lambda item: (item.section_label or "", item.page, item.page_to or item.page))

        group_counter = 0
        current_group: list[_DocumentEvidenceCandidate] = []
        current_key: str | None = None
        previous_page_to: int | None = None

        def flush_group() -> None:
            nonlocal group_counter, current_group, current_key, previous_page_to
            if not current_group or not current_key:
                current_group = []
                current_key = None
                previous_page_to = None
                return
            group_counter += 1
            page_from = min(item.page for item in current_group)
            page_to = max(item.page_to or item.page for item in current_group)
            page_window = f"{page_from}-{page_to}" if page_to > page_from else str(page_from)
            section_confidence = min(
                1.0,
                0.52 + (0.12 * min(len(current_group), 3)) + (0.08 if any(item.source_kind == "section" for item in current_group) else 0.0),
            )
            group_id = f"{self._normalize_for_search(current_key).replace(' ', '-') or 'section'}:{page_window}:{group_counter}"
            grounding_reason = "section_window" if len(current_group) > 1 else "single_section_anchor"
            for item in current_group:
                item.grounding_group_id = group_id
                item.page_window = page_window
                item.section_confidence = max(item.section_confidence, section_confidence)
                item.grounding_reason = grounding_reason
                item.support_span = max(item.support_span, len(current_group))
            current_group = []
            current_key = None
            previous_page_to = None

        for candidate in section_candidates:
            key = candidate.section_label or ""
            candidate_page_to = candidate.page_to or candidate.page
            contiguous = (
                current_group
                and current_key == key
                and previous_page_to is not None
                and candidate.page <= previous_page_to + 1
            )
            if not current_group or contiguous:
                current_group.append(candidate)
                current_key = key
                previous_page_to = max(previous_page_to or candidate_page_to, candidate_page_to)
                continue
            flush_group()
            current_group = [candidate]
            current_key = key
            previous_page_to = candidate_page_to
        flush_group()

        for fact_candidate in [item for item in candidates if item.source_kind == "fact"]:
            neighbors = [
                item
                for item in candidates
                if item is not fact_candidate
                and item.grounding_group_id
                and abs(item.page - fact_candidate.page) <= 1
                and (
                    not fact_candidate.section_label
                    or item.section_label == fact_candidate.section_label
                    or self._grounding_section_match(fact_candidate.section_label, item.section_label)
                )
            ]
            if not neighbors:
                continue
            best_neighbor = max(neighbors, key=lambda item: (item.support_span, item.section_confidence, item.retrieval_score, -item.page))
            fact_candidate.grounding_group_id = best_neighbor.grounding_group_id
            fact_candidate.page_window = best_neighbor.page_window
            fact_candidate.section_confidence = max(0.62, best_neighbor.section_confidence)
            fact_candidate.grounding_reason = "fact_with_local_support"
            fact_candidate.support_span = max(2, best_neighbor.support_span)
            if not fact_candidate.section_label:
                fact_candidate.section_label = best_neighbor.section_label

        for candidate in candidates:
            if candidate.grounding_group_id:
                continue
            page_to = candidate.page_to or candidate.page
            candidate.page_window = f"{candidate.page}-{page_to}" if page_to > candidate.page else str(candidate.page)
            candidate.grounding_reason = "isolated_segment"
            candidate.support_span = max(1, candidate.support_span)
            if candidate.section_label:
                candidate.section_confidence = max(candidate.section_confidence, 0.44)
        return candidates

    def _grounding_section_match(self, left: str | None, right: str | None) -> bool:
        left_norm = self._normalize_for_search(left)
        right_norm = self._normalize_for_search(right)
        if not left_norm or not right_norm:
            return False
        if left_norm in right_norm or right_norm in left_norm:
            return True
        left_tokens = set(left_norm.split())
        right_tokens = set(right_norm.split())
        overlap = left_tokens & right_tokens
        return len(overlap) >= 1 and any(token in overlap for token in {"proveedor", "adjudicatario", "organismo", "rut"})

    def _dedupe_by_snippet(
        self,
        candidates: list[_DocumentEvidenceCandidate],
    ) -> list[_DocumentEvidenceCandidate]:
        deduped: list[_DocumentEvidenceCandidate] = []
        seen: set[tuple[str, int]] = set()
        for candidate in candidates:
            key = (candidate.snippet, candidate.page)
            if key in seen:
                continue
            seen.add(key)
            deduped.append(candidate)
        return deduped

    def _build_page_candidates(self, page: DocumentPageText, document_metadata: dict | None) -> list[_DocumentEvidenceCandidate]:
        page_text = self._normalize_snippet(page.text_content)
        if not page_text:
            return []

        page_number = int(page.page_number)
        section_label = self._extract_section_label(page_text, page.metadata_json or {}, document_metadata or {})
        segments = self._split_page_into_segments(page_text)
        candidates: list[_DocumentEvidenceCandidate] = []

        if section_label:
            candidates.append(
                _DocumentEvidenceCandidate(
                    segment_source="document_page_text",
                    segment_id=None,
                    snippet=section_label,
                    page=page_number,
                    page_to=page_number,
                    confidence=0.66,
                    search_text=f"{section_label} {page_text}",
                    source_kind="section",
                    section_label=section_label,
                    heading_hint=section_label,
                    evidence_type="section_heading",
                    segment_type="section_heading",
                    generic_penalty=self._generic_penalty(section_label),
                    structural_score=0.72,
                )
            )

        for index, segment in enumerate(segments[:6]):
            candidates.append(
                _DocumentEvidenceCandidate(
                    segment_source="document_page_text",
                    segment_id=None,
                    snippet=segment,
                    page=page_number,
                    page_to=page_number,
                    confidence=0.6 if index == 0 else 0.56,
                    search_text=f"{section_label or ''} {segment}",
                    source_kind="segment",
                    section_label=section_label,
                    evidence_type="page_segment",
                    segment_type="page_segment",
                    generic_penalty=self._generic_penalty(segment),
                    structural_score=0.38 if section_label else 0.24,
                )
            )

        page_snippet = self._compact_page_snippet(page_text)
        if page_snippet:
            candidates.append(
                _DocumentEvidenceCandidate(
                    segment_source="document_page_text",
                    segment_id=None,
                    snippet=page_snippet,
                    page=page_number,
                    page_to=page_number,
                    confidence=0.52,
                    search_text=f"{section_label or ''} {page_snippet}",
                    source_kind="page",
                    section_label=section_label,
                    evidence_type="page_excerpt",
                    segment_type="page_excerpt",
                    generic_penalty=self._generic_penalty(page_snippet),
                    structural_score=0.14,
                )
            )
        return candidates

    def _candidate_from_segment(self, segment: DocumentSegment) -> _DocumentEvidenceCandidate:
        source_kind = "section" if segment.segment_type == "section_heading" else "segment" if segment.segment_type == "page_segment" else "page"
        structural_score = 0.72 if segment.segment_type == "section_heading" else 0.38 if segment.segment_type == "page_segment" else 0.14
        return _DocumentEvidenceCandidate(
            segment_source="document_segment",
            segment_id=str(segment.id),
            snippet=self._normalize_snippet(segment.text_content),
            page=segment.page_from,
            page_to=segment.page_to,
            confidence=float((segment.metadata_json or {}).get("confidence_hint", 0.66 if segment.segment_type == "section_heading" else 0.58)),
            search_text=" ".join(part for part in [segment.section_label, segment.text_content] if part),
            source_kind=source_kind,
            section_label=segment.section_label,
            heading_hint=segment.section_label,
            evidence_type=segment.segment_type,
            segment_type=segment.segment_type,
            generic_penalty=self._generic_penalty(segment.text_content),
            structural_score=structural_score,
        )

    def _extract_section_label(self, page_text: str, page_metadata: dict, document_metadata: dict) -> str | None:
        for source in (page_metadata or {}, document_metadata or {}):
            for key in ("section_label", "source_label", "source_title", "archive_prioritized_entry_name"):
                value = self._normalize_snippet(source.get(key))
                if value:
                    return value[:120]

        lines = [self._normalize_snippet(part) for part in re.split(r"[\r\n]+", page_text) if self._normalize_snippet(part)]
        for line in lines[:8]:
            if self._looks_like_heading(line):
                return line[:120]
        return None

    def _looks_like_heading(self, line: str) -> bool:
        normalized = self._normalize_for_search(line)
        if not normalized:
            return False
        if any(normalized.startswith(prefix) for prefix in HEADING_PREFIXES):
            return True
        compact_words = line.split()
        if len(compact_words) <= 10 and line.isupper():
            return True
        if re.match(r"^(seccion|section|capitulo|capítulo|clausula|cláusula|anexo)\b", normalized):
            return True
        return False

    def _split_page_into_segments(self, page_text: str) -> list[str]:
        normalized_text = page_text.replace("\r", "\n")
        paragraph_candidates = [
            self._normalize_snippet(chunk)
            for chunk in re.split(r"\n\s*\n|(?<=[\.\:\;])\s{2,}", normalized_text)
            if self._normalize_snippet(chunk)
        ]
        if paragraph_candidates:
            return [self._compact_page_snippet(chunk, limit=220) for chunk in paragraph_candidates[:8]]
        sentence_candidates = [
            self._normalize_snippet(chunk)
            for chunk in re.split(r"(?<=[\.\!\?])\s+", normalized_text)
            if self._normalize_snippet(chunk)
        ]
        if sentence_candidates:
            return [self._compact_page_snippet(chunk, limit=220) for chunk in sentence_candidates[:8]]
        return [self._compact_page_snippet(normalized_text, limit=220)]

    def _guess_fact_section_label(self, fact_name: str | None, snippet: str) -> str | None:
        if fact_name in SUMMARY_FACT_LABELS:
            return SUMMARY_FACT_LABELS[fact_name]
        extracted = self._extract_section_label(snippet, {}, {})
        return extracted

    def _generic_penalty(self, snippet: str) -> float:
        normalized = self._normalize_for_search(snippet)
        if not normalized:
            return 0.4
        penalty = 0.0
        if len(normalized.split()) < 3:
            penalty += 0.12
        penalty += 0.07 * sum(1 for term in GENERIC_SNIPPET_TERMS if term in normalized)
        if len(normalized) > 220:
            penalty += 0.08
        return penalty

    def _compact_page_snippet(self, text: str | None, limit: int = 240) -> str:
        compact = self._normalize_snippet(text)
        if not compact:
            return ""
        if len(compact) <= limit:
            return compact
        return compact[: limit - 3].rstrip() + "..."

    def _normalize_snippet(self, text: str | None) -> str:
        if not text:
            return ""
        compact = " ".join(str(text).split())
        return compact.strip()

    def _normalize_for_search(self, text: str | None) -> str:
        compact = self._normalize_snippet(text).lower()
        return re.sub(r"[^a-z0-9áéíóúñü]+", " ", compact)

    def _tokenize_question(self, question: str) -> list[str]:
        tokens = re.findall(r"[a-z0-9áéíóúñü]{2,}", self._normalize_for_search(question))
        filtered = [token for token in tokens if token not in QUESTION_STOP_WORDS]
        if filtered:
            return filtered
        return tokens

    def _apply_list_filters(self, stmt, query: ProductTenderListQuery, org_name_expr):
        if query.org_id:
            stmt = stmt.where(org_name_expr == query.org_id)
        if query.procurement_type:
            stmt = stmt.where(Tender.procurement_method == query.procurement_type)
        if query.status:
            stmt = stmt.where(Tender.status == query.status)
        if query.date_from:
            stmt = stmt.where(Tender.published_at >= datetime.combine(query.date_from, time.min))
        if query.date_to:
            stmt = stmt.where(Tender.published_at <= datetime.combine(query.date_to, time.max))
        if query.q:
            needle = f"%{query.q.lower()}%"
            stmt = stmt.where(
                or_(
                    func.lower(Tender.title).like(needle),
                    func.lower(func.coalesce(Tender.summary, "")).like(needle),
                    func.lower(func.coalesce(org_name_expr, "")).like(needle),
                )
            )
        return stmt

    def _organization_name_subquery(self):
        return (
            select(func.coalesce(ExtractedFact.fact_value_text, ExtractedFact.fact_value))
            .select_from(Document)
            .join(ExtractedFact, ExtractedFact.document_id == Document.id)
            .where(
                and_(
                    Document.tender_id == Tender.id,
                    ExtractedFact.fact_name == "organismo",
                )
            )
            .order_by(ExtractedFact.created_at.asc())
            .limit(1)
            .correlate(Tender)
            .scalar_subquery()
        )

    def _documents_count_subquery(self):
        return (
            select(func.count(Document.id))
            .where(Document.tender_id == Tender.id)
            .correlate(Tender)
            .scalar_subquery()
        )

    def _load_organization_name(self, session, tender_id: uuid.UUID) -> str | None:
        return session.scalar(
            select(func.coalesce(ExtractedFact.fact_value_text, ExtractedFact.fact_value))
            .select_from(Document)
            .join(ExtractedFact, ExtractedFact.document_id == Document.id)
            .where(Document.tender_id == tender_id, ExtractedFact.fact_name == "organismo")
            .order_by(ExtractedFact.created_at.asc())
            .limit(1)
        )

    def _get_tender(self, session, tender_id_or_external_id: str) -> Tender:
        tender = session.scalar(select(Tender).where(Tender.external_id == tender_id_or_external_id))
        if tender is None:
            try:
                tender_uuid = uuid.UUID(tender_id_or_external_id)
            except ValueError:
                tender_uuid = None
            if tender_uuid is not None:
                tender = session.scalar(select(Tender).where(Tender.id == tender_uuid))
        if tender is None:
            raise LookupError("tender not found")
        return tender

    def _build_tender_supplier_summary(self, enrichment: dict) -> ProductTenderSupplierSummary | None:
        suppliers = enrichment.get("suppliers") or []
        if not suppliers:
            return None
        supplier = suppliers[0]
        rut = self._normalize_rut(supplier.get("tax_id"))
        if not rut:
            return None
        return ProductTenderSupplierSummary(
            rut=rut,
            name=supplier.get("name"),
            link_basis=supplier.get("link_basis"),
            link_confidence=supplier.get("link_confidence"),
            evidence_status=supplier.get("source_fact"),
        )

    def _build_tender_supplier_snapshot(
        self,
        supplier_summary: ProductTenderSupplierSummary | None,
    ) -> ProductTenderSupplierSnapshot | None:
        if supplier_summary is None or not supplier_summary.rut:
            return None
        try:
            supplier = self._supplier_query_service.get_supplier(supplier_summary.rut)
            awards = self._supplier_query_service.list_supplier_awards(supplier_summary.rut, limit=6, offset=0)
        except LookupError:
            return None
        coverage = "high" if supplier.award_count and supplier.rupe_status else "medium" if (supplier.award_count or supplier.rupe_status) else "limited"
        return ProductTenderSupplierSnapshot(
            coverage=coverage,
            awards_count=supplier.award_count,
            recent_awards_count=min(len(awards), 3),
            top_orgs=[item.value for item in supplier.frequent_organizations[:3] if item.value],
            historical_amount_uyu=supplier.historical_amount_uyu,
            last_activity_at=supplier.last_activity_at,
        )

    def _build_tender_coverage_summary(
        self,
        *,
        documents: list[Document],
        supplier_summary: ProductTenderSupplierSummary | None,
        evidence_snapshot_id,
    ) -> ProductTenderCoverageSummary:
        total = len(documents)
        parsed = sum(1 for document in documents if document.text_extraction_status in {"completed", "completed_partial"})
        pending = max(0, total - parsed)
        if total == 0:
            completeness = "none"
        elif parsed == total:
            completeness = "high"
        elif parsed == 0:
            completeness = "low"
        else:
            completeness = "partial"

        evidence_strength = "high" if parsed and supplier_summary else "medium" if (parsed or supplier_summary or evidence_snapshot_id) else "low"
        important_gaps: list[str] = []
        if total == 0:
            important_gaps.append("No hay documentos visibles en el contrato de producto.")
        elif pending:
            important_gaps.append(f"Hay {pending} documento(s) todavia sin parsear; la extraccion puede quedar incompleta.")
        if supplier_summary is None:
            important_gaps.append("Todavia no hay supplier resuelto con evidencia suficiente.")
        if evidence_snapshot_id is None:
            important_gaps.append("No hay snapshot de evidencia consolidado para este tender.")

        return ProductTenderCoverageSummary(
            documents_total=total,
            documents_parsed=parsed,
            documents_pending=pending,
            extraction_completeness=completeness,
            evidence_strength=evidence_strength,
            important_gaps=important_gaps,
        )

    def _build_tender_decision_summary(
        self,
        *,
        tender: Tender,
        score: TenderScore | None,
        coverage_summary: ProductTenderCoverageSummary,
        supplier_summary: ProductTenderSupplierSummary | None,
    ) -> ProductTenderDecisionSummary:
        bucket = (score.opportunity_bucket if score else None) or ""
        if bucket == "follow" and coverage_summary.evidence_strength == "high" and coverage_summary.documents_parsed:
            recommendation = "Seguir"
            confidence_label = "Alta"
            summary = "Hay score favorable y soporte documental suficiente para avanzar con el analisis."
        elif coverage_summary.documents_total == 0 or coverage_summary.extraction_completeness in {"low", "none"}:
            recommendation = "Descartar"
            confidence_label = "Baja"
            summary = "La cobertura documental es demasiado debil para sostener una decision positiva hoy."
        else:
            recommendation = "Revisar"
            confidence_label = "Media"
            summary = "Conviene revisar evidencia y faltantes antes de decidir si seguir esta licitacion."

        if tender.status and tender.status.lower() not in {"active", "published", "planning"}:
            summary = f"Estado actual {tender.status}: {summary}"
        if supplier_summary and recommendation != "Descartar":
            summary = f"{summary} Hay supplier conectado por evidencia trazable."
        return ProductTenderDecisionSummary(
            recommendation=recommendation,
            summary=summary,
            confidence_label=confidence_label,
        )

    def _build_tender_next_steps(
        self,
        tender: Tender,
        documents: list[Document],
        supplier_summary: ProductTenderSupplierSummary | None,
        coverage_summary: ProductTenderCoverageSummary,
    ) -> list[ProductTenderNextStep]:
        next_steps = [
            ProductTenderNextStep(
                label="Ver en grafo",
                href=f"/graph-v1/?tender_id={tender.external_id}",
                kind="graph",
            )
        ]
        if documents:
            next_steps.append(
                ProductTenderNextStep(
                    label="Abrir documentos clave",
                    href=f"#/tender/{tender.external_id}?section=documents",
                    kind="documents",
                )
            )
            next_steps.append(
                ProductTenderNextStep(
                    label="Ir a evidencia",
                    href=f"#/tender/{tender.external_id}?section=evidence",
                    kind="evidence",
                )
            )
        if supplier_summary is not None:
            next_steps.append(
                ProductTenderNextStep(
                    label="Revisar proveedor",
                    href=f"#/supplier/{supplier_summary.rut}",
                    kind="supplier",
                )
            )
        if coverage_summary.important_gaps:
            next_steps.append(
                ProductTenderNextStep(
                    label="Validar faltantes",
                    href=f"#/tender/{tender.external_id}?section=coverage",
                    kind="gaps",
                )
            )
        return next_steps[:4]

    def _build_tender_key_documents(
        self,
        *,
        session,
        documents: list[Document],
        page_counts: dict[uuid.UUID, int],
        fact_stats: dict[uuid.UUID, dict[str, int | bool]],
        segment_counts: dict[uuid.UUID, int],
    ) -> list[ProductTenderKeyDocumentItem]:
        ranked_documents: list[tuple[float, ProductTenderKeyDocumentItem]] = []
        for document in documents:
            evidence_count = int((fact_stats.get(document.id) or {}).get("evidence_count") or 0)
            snippet_available = bool((fact_stats.get(document.id) or {}).get("snippet_available"))
            segment_count = int(segment_counts.get(document.id, 0) or 0)
            parsed = document.text_extraction_status in {"completed", "completed_partial"}
            document_type = (document.document_type or "").lower()
            pages = int(page_counts.get(document.id, 0) or 0)

            score = 0.0
            if parsed:
                score += 3.0
            if evidence_count:
                score += 3.5
            if snippet_available:
                score += 1.5
            if segment_count:
                score += 2.0
            if document_type in {"pliego", "pliego_base", "bases", "bases_y_condiciones"}:
                score += 2.0
            elif document_type in {"aclaracion", "anexo", "addenda"}:
                score += 1.0
            if pages:
                score += min(pages, 12) / 12

            signals: list[str] = []
            if evidence_count:
                signals.append("evidencia encontrada")
            if snippet_available:
                signals.append("snippet disponible")
            if segment_count:
                signals.append("segmentos persistidos")
            if parsed:
                signals.append("parseado")
            else:
                signals.append("pendiente de parseo")
            if document_type in {"pliego", "pliego_base", "bases", "bases_y_condiciones"}:
                signals.append("documento base")

            if evidence_count and snippet_available:
                reason = "Tiene evidencia trazable y snippets útiles para decidir rápido."
            elif evidence_count:
                reason = "Tiene facts extraídos que aceleran la revisión evidence-first."
            elif parsed and segment_count:
                reason = "Está parseado y tiene segmentos reutilizables para summary y Q&A."
            elif document_type in {"pliego", "pliego_base", "bases", "bases_y_condiciones"}:
                reason = "Es el documento base del llamado, aunque la señal extraída todavía es limitada."
            else:
                reason = "Se prioriza por disponibilidad documental, pero con señal limitada."

            if score >= 8:
                confidence = "alta"
            elif score >= 4.5:
                confidence = "media"
            else:
                confidence = "baja"

            best_evidence = self._build_key_document_best_evidence(
                session=session,
                document=document,
                parsed=parsed,
            )

            ranked_documents.append(
                (
                    score,
                    ProductTenderKeyDocumentItem(
                        id=str(document.id),
                        title=document.title or document.file_name,
                        document_type=document.document_type,
                        pages=pages,
                        parsed=parsed,
                        priority_reason=reason,
                        priority_confidence=confidence,
                        signals=signals[:5],
                        evidence_count=evidence_count,
                        segment_count=segment_count,
                        snippet_available=snippet_available,
                        best_evidence=best_evidence,
                    ),
                )
            )

        ranked_documents.sort(
            key=lambda item: (
                item[0],
                item[1].evidence_count,
                item[1].segment_count,
                item[1].parsed,
                item[1].pages,
            ),
            reverse=True,
        )
        return [item for _, item in ranked_documents[:3]]

    def _build_tender_key_facts(
        self,
        *,
        session,
        documents: list[Document],
        tender_external_id: str,
    ) -> list[ProductTenderKeyFactItem]:
        ranked_facts: list[tuple[float, ProductTenderKeyFactItem]] = []
        seen: set[tuple[str, str, int | None]] = set()
        for document in documents:
            parsed = document.text_extraction_status in {"completed", "completed_partial"}
            candidates = self._rank_summary_candidates(self._load_document_evidence_candidates(session, document.id))
            if not candidates:
                continue
            top = next(
                (candidate for candidate in candidates if self._is_useful_key_fact_candidate(candidate, document)),
                None,
            )
            if top is None:
                continue
            snippet = self._compact_page_snippet(top.snippet, limit=180)
            signature = (
                (top.fact_name or top.section_label or top.evidence_type or "hallazgo").lower(),
                snippet.lower(),
                top.page,
            )
            if signature in seen:
                continue
            seen.add(signature)
            score = float(top.confidence) + float(top.retrieval_score or 0.0)
            title = self._key_fact_title(top)
            signal_label = self._key_fact_signal_label(score=score, confidence=top.confidence)
            if parsed:
                score += 0.15
            if top.fact_name and any(term in top.fact_name.lower() for term in ("deadline", "guarante", "penalty", "award", "supplier", "amount", "payment", "evaluation")):
                score += 0.4
            combined = " ".join(filter(None, [top.fact_name, top.section_label, top.heading_hint, top.snippet])).lower()
            if any(term in combined for term in ("plazo", "garantia", "garant", "multa", "penal", "criterio", "oferta", "proveedor", "adjudicat", "precio", "pago", "entrega", "exclu")):
                score += 0.35
            ranked_facts.append(
                (
                    score,
                    ProductTenderKeyFactItem(
                        title=title,
                        fact_type=top.fact_name or top.evidence_type or top.segment_type,
                        signal_label=signal_label,
                        confidence=round(top.confidence, 3),
                        snippet=snippet,
                        document_id=str(document.id),
                        document_title=document.title or document.file_name,
                        page_from=top.page,
                        page_to=top.page_to or top.page,
                        section_label=top.section_label,
                        segment_source=top.segment_source,
                        action_ref=f"#/tender/{tender_external_id}?section=documents&document_id={document.id}&evidence=best",
                    ),
                )
            )
        ranked_facts.sort(
            key=lambda item: (
                item[0],
                item[1].confidence or 0.0,
                item[1].page_from or 0,
            ),
            reverse=True,
        )
        return [item for _, item in ranked_facts[:3]]

    def _build_key_document_best_evidence(
        self,
        *,
        session,
        document: Document,
        parsed: bool,
    ) -> ProductTenderKeyDocumentEvidence | None:
        candidates = self._load_document_evidence_candidates(session, document.id)
        ranked = self._rank_summary_candidates(candidates)
        if ranked:
            top = ranked[0]
            return ProductTenderKeyDocumentEvidence(
                snippet=self._compact_page_snippet(top.snippet, limit=220),
                evidence_type=top.evidence_type,
                page_from=top.page,
                page_to=top.page_to or top.page,
                confidence=round(top.confidence, 3),
                section_label=top.section_label,
                segment_source=top.segment_source,
                insufficient_reason=None,
            )
        if parsed:
            return ProductTenderKeyDocumentEvidence(
                snippet=None,
                evidence_type=None,
                page_from=None,
                page_to=None,
                confidence=None,
                section_label=None,
                segment_source=None,
                insufficient_reason="parsed_without_navigable_evidence",
            )
        return ProductTenderKeyDocumentEvidence(
            snippet=None,
            evidence_type=None,
            page_from=None,
            page_to=None,
            confidence=None,
            section_label=None,
            segment_source=None,
            insufficient_reason="document_not_parsed",
        )

    def _key_fact_title(self, candidate: _DocumentEvidenceCandidate) -> str:
        label = self._key_fact_label(candidate)
        value = (candidate.fact_value or "").strip()
        snippet = (candidate.snippet or "").strip()
        section_label = (candidate.section_label or "").strip()
        if value and len(value) <= 80:
            return f"{label}: {value}"
        if section_label and len(section_label) <= 72 and section_label.lower() not in {"pliego principal", "pliego", "anexo"}:
            return section_label
        if snippet:
            compact = self._compact_page_snippet(snippet, limit=88)
            return compact[:-3] if compact.endswith("...") else compact
        return label

    def _key_fact_signal_label(self, *, score: float, confidence: float) -> str:
        if score >= 3.0 or confidence >= 0.9:
            return "Señal alta"
        if score >= 1.8 or confidence >= 0.75:
            return "Señal media"
        return "Señal exploratoria"

    def _is_useful_key_fact_candidate(self, candidate: _DocumentEvidenceCandidate, document: Document) -> bool:
        snippet = (candidate.snippet or "").strip()
        section_label = (candidate.section_label or "").strip().lower()
        document_title = (document.title or document.file_name or "").strip().lower()
        if candidate.fact_name:
            return True
        if candidate.evidence_type == "section_heading" and section_label in {
            "",
            "pliego principal",
            "pliego",
            "anexo",
            document_title,
        }:
            return False
        if len(snippet) < 28 and not section_label:
            return False
        return candidate.confidence >= 0.55 or bool(section_label)

    def _build_supplier_evidence_summary(self, supplier) -> ProductSupplierEvidenceSummary:
        notes: list[str] = []
        sources: list[str] = []
        if supplier.rupe_status:
            sources.append("rupe")
        if supplier.dgi_cert_status:
            sources.append("dgi")
        if supplier.frequent_categories:
            notes.append(
                "La capa operacional hoy expone categorias basadas en procurement method; no se muestran como rubros de producto hasta tener taxonomia supplier-grade."
            )
        else:
            notes.append("No hay rubros/categorias product-grade disponibles en el contrato actual.")
        if not supplier.award_count:
            notes.append("No hay awards visibles para este supplier en la cobertura actual.")
        if supplier.dgi_status_note:
            notes.append(supplier.dgi_status_note)
        coverage = "high" if supplier.rupe_status and supplier.award_count else "medium" if (supplier.rupe_status or supplier.award_count) else "limited"
        if not sources:
            sources.append("operational_enrichment")
        return ProductSupplierEvidenceSummary(coverage=coverage, notes=notes, sources=sources)

    def _build_award_price_benchmark(
        self,
        session,
        *,
        tender: Tender,
        organization_name: str | None,
        window_months: int,
        supplier_tax_id: str | None,
        comparison_key: str | None,
    ) -> ProductAwardPriceBenchmarkResponse:
        normalized_org = self._normalize_benchmark_name(organization_name)
        normalized_supplier_tax_id = self._normalize_rut(supplier_tax_id)
        normalized_window_months = max(1, min(window_months, 60))
        cutoff = datetime.now(UTC) - timedelta(days=normalized_window_months * 30)
        query_text = comparison_key or tender.title
        query_tokens = self._award_benchmark_tokens(query_text)

        stmt = (
            select(SupplierAwardHistory)
            .where(
                SupplierAwardHistory.amount_uyu.is_not(None),
                SupplierAwardHistory.award_date.is_not(None),
                SupplierAwardHistory.award_date >= cutoff,
            )
            .order_by(SupplierAwardHistory.award_date.desc(), SupplierAwardHistory.created_at.desc())
        )
        if normalized_supplier_tax_id:
            stmt = stmt.where(SupplierAwardHistory.supplier_tax_id == normalized_supplier_tax_id)

        rows = session.scalars(stmt).all()
        candidates: list[_AwardBenchmarkCandidate] = []
        for row in rows:
            same_organization = bool(
                normalized_org
                and self._normalize_benchmark_name(row.buyer_normalized_name or row.buyer_name) == normalized_org
            )
            overlap_count = len(query_tokens & self._award_benchmark_tokens(row.award_title))
            if query_tokens:
                include = overlap_count >= 2 or (same_organization and overlap_count >= 1)
            else:
                include = same_organization
            if include:
                candidates.append(
                    _AwardBenchmarkCandidate(
                        row=row,
                        same_organization=same_organization,
                        overlap_count=overlap_count,
                    )
                )

        candidates.sort(
            key=lambda item: (
                item.same_organization,
                item.overlap_count,
                item.row.award_date or datetime.min.replace(tzinfo=UTC),
            ),
            reverse=True,
        )
        selected = candidates[:20]
        sample_size = len(selected)
        same_org_count = sum(1 for item in selected if item.same_organization)
        strong_overlap_count = sum(1 for item in selected if item.overlap_count >= 2)

        coverage = self._classify_award_benchmark_coverage(
            sample_size=sample_size,
            query_tokens=query_tokens,
            same_org_count=same_org_count,
            strong_overlap_count=strong_overlap_count,
        )

        warnings: list[str] = []
        notes: list[str] = []
        if query_tokens:
            notes.append("Comparabilidad armada con coincidencia textual prudente entre el tender actual y adjudicaciones historicas.")
        else:
            warnings.append("No se detecto una clave minima de comparabilidad; el benchmark no puede considerarse fuerte.")
        if normalized_org:
            notes.append("Se priorizaron adjudicaciones del mismo organismo cuando estuvieron disponibles.")
        else:
            warnings.append("No se detecto organismo del tender; la comparabilidad por comprador queda degradada.")
        if normalized_supplier_tax_id:
            notes.append("La muestra fue filtrada por supplier_tax_id.")
        if sample_size == 0:
            warnings.append("No hay adjudicaciones historicas comparables suficientes en la ventana consultada.")
        elif sample_size < 5:
            warnings.append("Muestra historica acotada; usar como referencia orientativa, no como ancla fuerte.")
        if normalized_org and sample_size and same_org_count < sample_size:
            warnings.append("La muestra mezcla adjudicaciones de mas de un organismo.")
        if coverage != "strong":
            warnings.append("La comparabilidad es parcial o insuficiente; no usar este benchmark como recomendacion comercial fuerte.")

        amounts = [float(item.row.amount_uyu) for item in selected if item.row.amount_uyu is not None]
        reference = selected[0].row if selected else None
        historical_series = [
            ProductAwardPriceBenchmarkSeriesItem(
                date=item.row.award_date,
                award_price=float(item.row.amount_uyu),
                supplier=item.row.supplier_name,
                organization=item.row.buyer_name,
                ocid=item.row.ocid,
                source_url=item.row.source_url or item.row.award_document_url,
            )
            for item in selected
            if item.row.amount_uyu is not None
        ]

        return ProductAwardPriceBenchmarkResponse(
            meta=ProductAwardPriceBenchmarkMeta(
                generated_at=datetime.now(UTC),
                currency="UYU",
                benchmark_scope="historical_awards",
                window_months=normalized_window_months,
                context_label=(comparison_key or tender.title or "Benchmark historico de adjudicaciones"),
                tender_id=tender.external_id,
                organization_name=organization_name,
                comparison_key=comparison_key,
            ),
            benchmark_summary=ProductAwardPriceBenchmarkSummary(
                sample_size=sample_size,
                reference_award_price=float(reference.amount_uyu) if reference and reference.amount_uyu is not None else None,
                min_price=min(amounts) if amounts else None,
                median_price=float(statistics.median(amounts)) if amounts else None,
                max_price=max(amounts) if amounts else None,
                reference_supplier=reference.supplier_name if reference else None,
                reference_organization=reference.buyer_name if reference else None,
                data_quality=coverage,
                comparability=coverage,
            ),
            historical_series=historical_series,
            coverage=ProductAwardPriceBenchmarkCoverage(
                coverage=coverage,
                comparability=coverage,
                sample_size=sample_size,
                same_organization_matches=same_org_count,
                notes=self._dedupe_text_values(notes),
            ),
            warnings=self._dedupe_text_values(warnings),
            actions=ProductAwardPriceBenchmarkActions(
                product_v2_href=f"/product-v2/#/tenders/{tender.external_id}",
                supplier_v2_href=f"/supplier-v2/?rut={normalized_supplier_tax_id}&mode=live" if normalized_supplier_tax_id else None,
            ),
        )

    def _build_import_cost_estimator(
        self,
        *,
        tender: Tender,
        organization_name: str | None,
        documents: list[Document],
        page_rows,
        fact_rows,
    ) -> ProductImportCostEstimatorResponse:
        parsed_documents = sum(
            1 for document in documents if document.text_extraction_status in {"completed", "completed_partial"}
        )
        matched_terms: set[str] = set()
        ncm_codes: set[str] = set()
        origin_countries: set[str] = set()
        incoterms: set[str] = set()
        candidates: list[_ImportCostReferenceCandidate] = []
        seen_reference_signatures: set[tuple[str, int | None, float, str | None]] = set()

        for row in page_rows:
            self._collect_import_context_from_text(
                snippet=row.text_content,
                document_id=str(row.document_id),
                page=row.page_number,
                observed_at=row.downloaded_at,
                source_url=row.source_url,
                source_type="document_page_text",
                matched_terms=matched_terms,
                ncm_codes=ncm_codes,
                origin_countries=origin_countries,
                incoterms=incoterms,
                candidates=candidates,
                seen_reference_signatures=seen_reference_signatures,
            )
        for row in fact_rows:
            self._collect_import_context_from_text(
                snippet=row.source_snippet,
                document_id=str(row.document_id),
                page=row.page_from,
                observed_at=row.downloaded_at,
                source_url=row.source_url,
                source_type="extracted_fact",
                matched_terms=matched_terms,
                ncm_codes=ncm_codes,
                origin_countries=origin_countries,
                incoterms=incoterms,
                candidates=candidates,
                seen_reference_signatures=seen_reference_signatures,
            )

        candidates.sort(
            key=lambda item: (
                item.observed_at or datetime.min.replace(tzinfo=UTC),
                item.page or 0,
                item.reference_value,
            ),
            reverse=True,
        )
        reference_series = [
            ProductImportReferenceSeriesItem(
                observed_at=item.observed_at,
                reference_value=item.reference_value,
                currency=item.currency,
                incoterm=item.incoterm,
                origin_country=item.origin_country,
                document_id=item.document_id,
                page=item.page,
                snippet=self._compact_page_snippet(item.snippet, limit=220),
                source_type=item.source_type,
                source_url=item.source_url,
            )
            for item in candidates[:12]
        ]

        confidence = self._classify_import_cost_confidence(
            sample_size=len(candidates),
            parsed_documents=parsed_documents,
            has_ncm=bool(ncm_codes),
            has_origin=bool(origin_countries),
            has_incoterm=bool(incoterms),
        )
        warnings: list[str] = []
        coverage_notes: list[str] = []
        if not documents:
            warnings.append("No hay documentos asociados al tender para observar contexto importador.")
        if documents and parsed_documents == 0:
            warnings.append("Hay documentos, pero ninguno esta parseado; el proxy queda sin base textual observable.")
        if not ncm_codes:
            warnings.append("No se detecto NCM en el expediente actual.")
        else:
            coverage_notes.append("Se detectaron referencias de NCM dentro del expediente.")
        if not origin_countries:
            warnings.append("No se detecto pais de origen en la evidencia disponible.")
        else:
            coverage_notes.append("Se detectaron referencias de origen en la evidencia disponible.")
        if not incoterms:
            warnings.append("No se detectaron Incoterms en los documentos visibles.")
        if not candidates:
            warnings.append("No se observaron referencias monetarias en USD asociadas a contexto importador dentro del tender.")
        elif len(candidates) < 2:
            warnings.append("La muestra de referencias monetarias es acotada; usar solo como proxy exploratorio.")
        if confidence != "strong":
            warnings.append("Este slice expone contexto/proxy observado; no debe leerse como costo landed exacto ni cotizacion comercial.")

        values = [item.reference_value for item in candidates]
        average_value = statistics.fmean(values) if values else None

        return ProductImportCostEstimatorResponse(
            meta=ProductImportCostEstimatorMeta(
                generated_at=datetime.now(UTC),
                proxy_scope="tender_document_context",
                tender_id=tender.external_id,
                context_label=tender.title or "Import cost proxy",
                organization_name=organization_name,
                matching_basis="document_observed_import_context",
                currency="USD",
            ),
            cost_proxy_summary=ProductImportCostProxySummary(
                sample_size=len(candidates),
                min_reference_value=min(values) if values else None,
                median_reference_value=float(statistics.median(values)) if values else None,
                average_reference_value=float(average_value) if average_value is not None else None,
                max_reference_value=max(values) if values else None,
                confidence=confidence,
                matching_strength=confidence,
                unit_label="observed_price_proxy",
                origin_countries=sorted(origin_countries),
                ncm_codes=sorted(ncm_codes),
            ),
            observed_import_context=ProductImportObservedContext(
                item_label=tender.title or "Tender",
                ncm_codes=sorted(ncm_codes),
                origin_countries=sorted(origin_countries),
                incoterms=sorted(incoterms),
                matched_terms=sorted(matched_terms),
                documents_considered=len(documents),
                evidence_count=len(candidates),
            ),
            reference_series=reference_series,
            coverage=ProductImportCostCoverage(
                coverage=confidence,
                matching_strength=confidence,
                documents_considered=len(documents),
                parsed_documents=parsed_documents,
                matched_evidence_count=len(candidates),
                notes=self._dedupe_text_values(coverage_notes),
            ),
            warnings=self._dedupe_text_values(warnings),
            disclaimers=[
                "Import cost estimator v1 expone contexto/proxy observado en el expediente; no representa costo landed exacto.",
                "No sustituye liquidacion aduanera, cotizacion comercial ni calculo tributario completo.",
                "La ausencia de NCM, origen o referencias USD reduce la confiabilidad del proxy.",
            ],
            actions=ProductImportCostActions(
                product_v2_href=f"/product-v2/#/tenders/{tender.external_id}",
                award_price_benchmark_href=f"/award-price-benchmark-v1/?tender_id={tender.external_id}&mode=live",
            ),
        )

    def _build_pricing_intelligence(
        self,
        *,
        tender: Tender,
        organization_name: str | None,
        window_months: int,
        benchmark: ProductAwardPriceBenchmarkResponse,
        import_cost: ProductImportCostEstimatorResponse,
    ) -> ProductPricingIntelligenceResponse:
        concentration = self._build_pricing_concentration_context(benchmark)
        benchmark_coverage = benchmark.coverage.coverage
        import_coverage = import_cost.coverage.coverage
        confidence = self._classify_pricing_intelligence_confidence(
            benchmark_coverage=benchmark_coverage,
            import_coverage=import_coverage,
            benchmark_sample_size=benchmark.benchmark_summary.sample_size,
            import_sample_size=import_cost.cost_proxy_summary.sample_size,
        )

        warnings: list[str] = []
        notes: list[str] = []
        sources_used = ["award_price_benchmark", "import_cost_proxy"]
        sources_missing: list[str] = []

        if benchmark_coverage == "strong":
            notes.append("El benchmark historico aporta una referencia principal usable para este tender.")
        elif benchmark_coverage == "partial":
            warnings.append("El benchmark historico es parcial; usarlo como ancla orientativa y no como precio objetivo.")
        else:
            warnings.append("No hay benchmark historico suficientemente comparable para sostener una lectura fuerte.")
            sources_missing.append("benchmark_strong")

        if import_coverage == "strong":
            notes.append("El contexto importador observable refuerza la lectura de pricing con evidencia documental.")
        elif import_coverage == "partial":
            warnings.append("El proxy importador es parcial; sirve como contexto, no como costo real.")
        else:
            warnings.append("No hay suficiente contexto importador observable para reforzar la lectura de pricing.")
            sources_missing.append("import_context_strong")

        if benchmark_coverage == "strong" and import_coverage in {"partial", "insufficient"}:
            notes.append("La lectura depende principalmente de benchmark historico; el contexto importador no alcanza para ajuste fuerte.")
        if benchmark_coverage in {"partial", "insufficient"} and import_coverage == "strong":
            notes.append("La lectura depende mas del contexto importador que del benchmark historico.")
        if benchmark.benchmark_summary.sample_size and concentration.supplier_count <= 2:
            warnings.append("La muestra comparable tiene pocos suppliers; la concentracion descriptiva puede sobrerreaccionar.")
        if concentration.coverage != "insufficient":
            sources_used.append("concentration_context")
        else:
            sources_missing.append("concentration_context")
        if concentration.coverage == "high":
            notes.append("La concentracion observada puede afectar la interpretacion del benchmark historico.")

        pricing_notes = [
            f"Fuentes usadas: {', '.join(sources_used)}.",
            "No devuelve target price exacto ni recomendacion automatica de oferta.",
        ]
        pricing_notes.extend(notes)

        return ProductPricingIntelligenceResponse(
            meta=ProductPricingIntelligenceMeta(
                generated_at=datetime.now(UTC),
                tender_id=tender.external_id,
                context_label=tender.title or "Pricing intelligence",
                organization_name=organization_name,
                window_months=max(1, min(window_months, 60)),
                sources_used=sources_used,
            ),
            pricing_summary=ProductPricingSummary(
                confidence=confidence,
                sample_size=max(
                    benchmark.benchmark_summary.sample_size,
                    import_cost.cost_proxy_summary.sample_size,
                ),
                benchmark_min_price=benchmark.benchmark_summary.min_price,
                benchmark_median_price=benchmark.benchmark_summary.median_price,
                benchmark_max_price=benchmark.benchmark_summary.max_price,
                benchmark_currency=benchmark.meta.currency,
                import_proxy_min_value=import_cost.cost_proxy_summary.min_reference_value,
                import_proxy_median_value=import_cost.cost_proxy_summary.median_reference_value,
                import_proxy_max_value=import_cost.cost_proxy_summary.max_reference_value,
                import_proxy_currency=import_cost.meta.currency,
                comparability=benchmark.benchmark_summary.comparability,
                notes=self._dedupe_text_values(pricing_notes),
            ),
            benchmark_context=ProductPricingBenchmarkContext(
                coverage=benchmark.coverage.coverage,
                sample_size=benchmark.benchmark_summary.sample_size,
                same_organization_matches=benchmark.coverage.same_organization_matches,
                reference_award_price=benchmark.benchmark_summary.reference_award_price,
                currency=benchmark.meta.currency,
                warnings=self._dedupe_text_values(benchmark.warnings),
            ),
            concentration_context=concentration,
            import_cost_context=ProductPricingImportCostContext(
                coverage=import_cost.coverage.coverage,
                sample_size=import_cost.cost_proxy_summary.sample_size,
                currency=import_cost.meta.currency,
                origin_countries=import_cost.cost_proxy_summary.origin_countries,
                ncm_codes=import_cost.cost_proxy_summary.ncm_codes,
                warnings=self._dedupe_text_values(import_cost.warnings),
            ),
            coverage=ProductPricingCoverage(
                coverage=confidence,
                sources_available=sources_used,
                sources_missing=sources_missing,
                notes=self._dedupe_text_values(notes),
            ),
            warnings=self._dedupe_text_values(warnings),
            disclaimers=[
                "Pricing intelligence v1 resume contexto observable de pricing; no es un pricing engine.",
                "No devuelve precio objetivo exacto ni recomendacion automatica de oferta final.",
                "Las fuentes pueden tener cobertura parcial o contradicciones; leer siempre benchmark, concentracion e import proxy en conjunto.",
            ],
            actions=ProductPricingActions(
                product_v2_href=f"/product-v2/#/tenders/{tender.external_id}",
                award_price_benchmark_href=f"/award-price-benchmark-v1/?tender_id={tender.external_id}&mode=live",
                import_cost_estimator_href=f"/import-cost-estimator-v1/?tender_id={tender.external_id}&mode=live",
            ),
        )

    def _build_intelligence_overview(
        self,
        *,
        tender_detail: ProductTenderDetailResponse,
        pricing: ProductPricingIntelligenceResponse,
        window_months: int,
    ) -> ProductIntelligenceOverviewResponse:
        benchmark = self._summarize_intelligence_benchmark(pricing)
        concentration = ProductIntelligenceOverviewConcentration(
            coverage=pricing.concentration_context.coverage,
            level=pricing.concentration_context.coverage,
            top_1_share=pricing.concentration_context.top_1_share,
            top_3_share=pricing.concentration_context.top_3_share,
            supplier_count=pricing.concentration_context.supplier_count,
            notes=list(pricing.concentration_context.notes),
        )
        import_cost = self._summarize_intelligence_import_cost(pricing)
        risk = self._summarize_intelligence_risk(tender_detail)
        coverage = self._classify_intelligence_overview_coverage(
            pricing_coverage=pricing.coverage.coverage,
            risk_coverage=risk.coverage,
        )
        observable_overview = self._build_observable_intelligence_overview(
            tender_detail=tender_detail,
            pricing=pricing,
            benchmark=benchmark,
            concentration=concentration,
            import_cost=import_cost,
            risk=risk,
            coverage=coverage,
            window_months=window_months,
        )
        actions = self._adapt_observable_actions(observable_overview)
        deep_links = self._adapt_observable_deep_links(observable_overview)

        warnings = self._dedupe_text_values([*pricing.warnings, *risk.notes])
        disclaimers = self._dedupe_text_values(
            [
                *pricing.disclaimers,
                "Esta vista compone seÃ±ales observables y coverage disponible; no reemplaza criterio comercial ni legal.",
            ]
        )
        opportunity_notes = self._dedupe_text_values(
            [
                *pricing.pricing_summary.notes,
                "Los links profundos permiten abrir cada slice sin duplicar toda su UI dentro de product-v2.",
            ]
        )
        if pricing.pricing_summary.confidence == "strong":
            opportunity_summary = "Hay suficiente contexto observable para una primera lectura unificada de pricing, benchmark y coverage."
        elif pricing.pricing_summary.confidence == "partial":
            opportunity_summary = "La oportunidad muestra seÃ±ales utiles, pero parte del contexto sigue incompleto y conviene profundizar en los slices aislados."
        else:
            opportunity_summary = "La oportunidad todavia no tiene coverage suficiente para una lectura fuerte; se muestran solo seÃ±ales parciales."

        context_query_parts = [
            ("tender_id", tender_detail.id),
            ("organization_name", pricing.meta.organization_name or ""),
            ("window_months", str(max(1, min(window_months, 60)))),
            ("mode", "live"),
        ]
        context_query = "&".join(f"{key}={value}" for key, value in context_query_parts if value)

        return ProductIntelligenceOverviewResponse(
            meta=ProductIntelligenceOverviewMeta(
                generated_at=datetime.now(UTC),
                tender_id=tender_detail.id,
                organization_name=pricing.meta.organization_name,
                window_months=max(1, min(window_months, 60)),
                context_label=pricing.meta.context_label,
                sources_used=list(pricing.meta.sources_used),
            ),
            opportunity_overview=ProductIntelligenceOverviewOpportunity(
                confidence=observable_overview.confidence_level,
                summary=observable_overview.summary,
                notes=list(observable_overview.notes),
            ),
            pricing_intelligence=ProductIntelligenceOverviewPricing(
                confidence=pricing.pricing_summary.confidence,
                reference_range_min=pricing.pricing_summary.benchmark_min_price,
                reference_range_median=pricing.pricing_summary.benchmark_median_price,
                reference_range_max=pricing.pricing_summary.benchmark_max_price,
                currency=pricing.pricing_summary.benchmark_currency,
                sample_size=pricing.pricing_summary.sample_size,
                notes=list(pricing.pricing_summary.notes),
            ),
            award_price_benchmark=benchmark,
            risk_radar=risk,
            competitor_concentration=concentration,
            import_cost_proxy=import_cost,
            coverage=coverage,
            warnings=[warning.message for warning in observable_overview.warnings],
            disclaimers=[disclaimer.message for disclaimer in observable_overview.disclaimers],
            actions=actions,
            deep_links=deep_links,
        )

    def _build_observable_intelligence_overview(
        self,
        *,
        tender_detail: ProductTenderDetailResponse,
        pricing: ProductPricingIntelligenceResponse,
        benchmark: ProductIntelligenceOverviewBenchmark,
        concentration: ProductIntelligenceOverviewConcentration,
        import_cost: ProductIntelligenceOverviewImportCost,
        risk: ProductIntelligenceOverviewRisk,
        coverage: ProductIntelligenceOverviewCoverage,
        window_months: int,
    ) -> ObservableIntelligenceOverview:
        opportunity_summary = ObservableIntelligenceLanguage.overview_summary(
            pricing.pricing_summary.confidence,
            strong_subject="Hay suficiente contexto observable para una primera lectura unificada.",
            partial_subject="Hay contexto observable parcial y conviene profundizar en los slices aislados.",
            insufficient_subject="El contexto observable sigue siendo insuficiente para una lectura firme; se muestran solo señales parciales.",
        )

        context_query_parts = [
            ("tender_id", tender_detail.id),
            ("organization_name", pricing.meta.organization_name or ""),
            ("window_months", str(max(1, min(window_months, 60)))),
            ("mode", "live"),
        ]
        context_query = "&".join(f"{key}={value}" for key, value in context_query_parts if value)

        opportunity_summary = ObservableIntelligenceSummaryBuilder.build_overview_summary(
            coverage_level=coverage.coverage,
            confidence_level=pricing.pricing_summary.confidence,
            warning_count=len(self._dedupe_text_values([*pricing.warnings, *risk.notes])),
            signal_count=len(risk.key_signals),
            has_visible_evidence=risk.coverage in {"strong", "partial"},
            insufficiency_markers=ObservableIntelligenceNotes.count_markers(len(coverage.sources_missing)),
            strong_subject="Hay suficiente contexto observable para una primera lectura unificada.",
            partial_subject="Hay contexto observable parcial y conviene profundizar en los slices aislados.",
            insufficient_subject="El contexto observable sigue siendo insuficiente para una lectura firme; se muestran solo senales parciales.",
        )

        return ObservableIntelligenceBuilder.build_intelligence_overview(
            summary=opportunity_summary,
            confidence_level=coverage.coverage,
            notes=[
                *pricing.pricing_summary.notes,
                ObservableIntelligenceLanguage.drilldown_note(),
            ],
            coverage=ObservableIntelligenceBuilder.build_coverage_summary(
                coverage=coverage.coverage,
                sources_available=coverage.sources_available,
                sources_missing=coverage.sources_missing,
                notes=coverage.notes,
            ),
            warnings=ObservableIntelligenceBuilder.build_warnings([*pricing.warnings, *risk.notes]),
            disclaimers=ObservableIntelligenceBuilder.build_disclaimers(
                [
                    *pricing.disclaimers,
                    ObservableIntelligenceLanguage.complementary_disclaimer(),
                ]
            ),
            actions=[
                ObservableIntelligenceBuilder.build_action(
                    key="product_v2",
                    label=ObservableIntelligenceLanguage.open_context_label("product-v2"),
                    href=f"/product-v2/#/tender/{tender_detail.id}",
                ),
                ObservableIntelligenceBuilder.build_action(
                    key="graph_v1",
                    label=ObservableIntelligenceLanguage.open_context_label("graph-v1"),
                    href=f"/graph-v1/?tender_id={tender_detail.id}",
                ),
            ],
            deep_links=[
                ObservableIntelligenceBuilder.build_deep_link(
                    key="pricing_intelligence",
                    label=ObservableIntelligenceLanguage.open_detail_label("pricing"),
                    href=f"/pricing-intelligence-v1/?{context_query}",
                ),
                ObservableIntelligenceBuilder.build_deep_link(
                    key="award_price_benchmark",
                    label=ObservableIntelligenceLanguage.open_detail_label("benchmark historico"),
                    href=f"/award-price-benchmark-v1/?{context_query}",
                ),
                ObservableIntelligenceBuilder.build_deep_link(
                    key="risk_radar",
                    label=ObservableIntelligenceLanguage.open_detail_label("radar de riesgo"),
                    href=f"/risk-radar-v2/?tender_id={tender_detail.id}&mode=live",
                ),
                ObservableIntelligenceBuilder.build_deep_link(
                    key="competitor_concentration",
                    label=ObservableIntelligenceLanguage.open_detail_label("concentracion descriptiva"),
                    href=f"/competitor-concentration-v1/?tender_id={tender_detail.id}&organization_name={pricing.meta.organization_name or ''}&window_months={max(1, min(window_months, 60))}&mode=live",
                ),
                ObservableIntelligenceBuilder.build_deep_link(
                    key="import_cost_estimator",
                    label=ObservableIntelligenceLanguage.open_detail_label("proxy de importacion"),
                    href=f"/import-cost-estimator-v1/?tender_id={tender_detail.id}&mode=live",
                ),
            ],
            blocks=[
                ObservableIntelligenceBuilder.build_insight_block(
                    key="pricing_intelligence",
                    title="Pricing intelligence",
                    confidence=pricing.pricing_summary.confidence,
                    coverage=pricing.coverage.coverage,
                    summary=self._build_observable_pricing_summary(pricing),
                    notes=pricing.pricing_summary.notes,
                ),
                ObservableIntelligenceBuilder.build_insight_block(
                    key="award_price_benchmark",
                    title="Award price benchmark",
                    confidence=benchmark.coverage,
                    coverage=benchmark.coverage,
                    summary=self._build_observable_benchmark_summary(benchmark),
                    notes=benchmark.notes,
                ),
                self._build_observable_risk_block(tender_detail=tender_detail, risk=risk),
                ObservableIntelligenceBuilder.build_insight_block(
                    key="competitor_concentration",
                    title="Competitor concentration",
                    confidence=concentration.coverage,
                    coverage=concentration.coverage,
                    summary=self._build_observable_concentration_summary(concentration),
                    notes=concentration.notes,
                ),
                ObservableIntelligenceBuilder.build_insight_block(
                    key="import_cost_proxy",
                    title="Import cost proxy",
                    confidence=import_cost.confidence,
                    coverage=import_cost.coverage,
                    summary=self._build_observable_import_summary(import_cost),
                    notes=import_cost.notes,
                ),
            ],
        )

    def _build_observable_pricing_summary(
        self,
        pricing: ProductPricingIntelligenceResponse,
    ) -> str:
        if pricing.pricing_summary.confidence == "strong":
            return "Hay benchmark historico e import proxy suficientes para una lectura inicial de pricing."
        if pricing.pricing_summary.confidence == "partial":
            return "La lectura de pricing es util, pero parte del contexto comparable sigue incompleto."
        return "La lectura de pricing todavia es insuficiente para una referencia fuerte."

    def _build_observable_benchmark_summary(
        self,
        benchmark: ProductIntelligenceOverviewBenchmark,
    ) -> str:
        if benchmark.sample_size:
            return f"El benchmark resume {benchmark.sample_size} adjudicaciones comparables observadas."
        return "No hay adjudicaciones comparables suficientes para un benchmark util."

    def _build_observable_concentration_summary(
        self,
        concentration: ProductIntelligenceOverviewConcentration,
    ) -> str:
        if concentration.supplier_count:
            return (
                f"La lectura descriptiva cubre {concentration.supplier_count} suppliers visibles "
                f"y una participacion top-1 de {concentration.top_1_share:.0%}."
            )
        return "No hay universo comparable suficiente para leer concentracion con confianza."

    def _build_observable_import_summary(
        self,
        import_cost: ProductIntelligenceOverviewImportCost,
    ) -> str:
        if import_cost.sample_size:
            return f"El proxy importador usa {import_cost.sample_size} referencias documentales observadas."
        return "No se detecto contexto importador suficiente para usar como proxy."

    def _build_observable_risk_block(
        self,
        *,
        tender_detail: ProductTenderDetailResponse,
        risk: ProductIntelligenceOverviewRisk,
    ):
        signals: list[ObservableSignal] = []
        days_to_deadline = None
        if tender_detail.published_at and tender_detail.deadline:
            days_to_deadline = max(
                0,
                int((tender_detail.deadline - tender_detail.published_at).total_seconds() // 86400),
            )
        if days_to_deadline is not None and days_to_deadline <= 10:
            signals.append(
                ObservableIntelligenceBuilder.build_signal(
                    code="plazo_corto",
                    label="Plazo corto",
                    summary="El plazo entre publicacion y cierre es corto para una lectura comoda del expediente.",
                    severity="medium",
                    evidence=ObservableIntelligenceBuilder.build_evidence_reference(
                        source_label="Calendario del tender",
                    ),
                )
            )
        if tender_detail.coverage_summary.documents_total == 0:
            signals.append(
                ObservableIntelligenceBuilder.build_signal(
                    code="sin_cobertura_documental",
                    label="Sin cobertura documental",
                    summary="No hay documentos visibles para sostener una lectura documental mas firme.",
                    severity="medium",
                    evidence=ObservableIntelligenceBuilder.build_evidence_reference(
                        source_label="Coverage documental",
                    ),
                )
            )
        elif tender_detail.coverage_summary.documents_pending or tender_detail.coverage_summary.extraction_completeness in {"none", "partial"}:
            signals.append(
                ObservableIntelligenceBuilder.build_signal(
                    code="cobertura_documental_incompleta",
                    label="Cobertura documental incompleta",
                    summary="Todavia hay documentos pendientes o extraccion parcial dentro del expediente.",
                    severity="medium",
                    evidence=ObservableIntelligenceBuilder.build_evidence_reference(
                        source_label="Coverage documental",
                    ),
                )
            )
        return ObservableIntelligenceBuilder.build_insight_block(
            key="risk_radar",
            title="Risk radar",
            confidence=risk.coverage,
            coverage=risk.coverage,
            summary=self._build_observable_risk_summary(risk),
            notes=risk.notes,
            signals=signals,
        )

    def _build_observable_risk_summary(
        self,
        risk: ProductIntelligenceOverviewRisk,
    ) -> str:
        if risk.coverage == "strong":
            return "La lectura de riesgo operativo se apoya en coverage documental suficiente."
        if risk.coverage == "partial":
            return "La lectura de riesgo operativo es parcial y se apoya en coverage documental incompleto."
        return "La lectura de riesgo operativo sigue dominada por faltantes de coverage."

    def _adapt_observable_actions(
        self,
        overview: ObservableIntelligenceOverview,
    ) -> ProductIntelligenceOverviewActions:
        lookup = {action.key: action.href for action in overview.actions}
        return ProductIntelligenceOverviewActions(
            product_v2_href=lookup.get("product_v2"),
            graph_v1_href=lookup.get("graph_v1"),
        )

    def _adapt_observable_deep_links(
        self,
        overview: ObservableIntelligenceOverview,
    ) -> ProductIntelligenceOverviewDeepLinks:
        lookup = {link.key: link.href for link in overview.deep_links}
        return ProductIntelligenceOverviewDeepLinks(
            pricing_intelligence_href=lookup.get("pricing_intelligence"),
            award_price_benchmark_href=lookup.get("award_price_benchmark"),
            risk_radar_href=lookup.get("risk_radar"),
            competitor_concentration_href=lookup.get("competitor_concentration"),
            import_cost_estimator_href=lookup.get("import_cost_estimator"),
        )

    def _summarize_intelligence_benchmark(
        self,
        pricing: ProductPricingIntelligenceResponse,
    ) -> ProductIntelligenceOverviewBenchmark:
        notes = list(pricing.benchmark_context.warnings)
        if pricing.benchmark_context.reference_award_price is None:
            notes.append("No hay referencia puntual adjudicada en el contexto actual.")
        return ProductIntelligenceOverviewBenchmark(
            coverage=pricing.benchmark_context.coverage,
            sample_size=pricing.benchmark_context.sample_size,
            median_price=pricing.pricing_summary.benchmark_median_price,
            currency=pricing.benchmark_context.currency,
            notes=self._dedupe_text_values(notes),
        )

    def _summarize_intelligence_import_cost(
        self,
        pricing: ProductPricingIntelligenceResponse,
    ) -> ProductIntelligenceOverviewImportCost:
        notes = list(pricing.import_cost_context.warnings)
        if not notes and pricing.import_cost_context.coverage == "insufficient":
            notes.append(ObservableIntelligenceNotes.missing_context_note("contexto importador observable"))
        return ProductIntelligenceOverviewImportCost(
            coverage=pricing.import_cost_context.coverage,
            confidence=pricing.import_cost_context.coverage,
            reference_min=pricing.pricing_summary.import_proxy_min_value,
            reference_median=pricing.pricing_summary.import_proxy_median_value,
            reference_max=pricing.pricing_summary.import_proxy_max_value,
            currency=pricing.pricing_summary.import_proxy_currency,
            sample_size=pricing.import_cost_context.sample_size,
            notes=self._dedupe_text_values(notes),
        )

    def _summarize_intelligence_risk(
        self,
        tender_detail: ProductTenderDetailResponse,
    ) -> ProductIntelligenceOverviewRisk:
        raw_strength = tender_detail.coverage_summary.evidence_strength or "low"
        coverage = "insufficient"
        if raw_strength in {"high", "strong"}:
            coverage = "strong"
        elif raw_strength in {"medium", "partial"}:
            coverage = "partial"
        key_signals: list[str] = []
        if tender_detail.coverage_summary.documents_pending:
            key_signals.append("documents_pending")
        if tender_detail.coverage_summary.extraction_completeness in {"none", "partial"}:
            key_signals.append("partial_extraction")
        key_signals.extend(tender_detail.coverage_summary.important_gaps[:2])
        notes = list(tender_detail.coverage_summary.important_gaps)
        if not notes:
            notes.append(ObservableIntelligenceNotes.no_observed_signal_note("riesgos operativos"))
        level = "insufficient"
        if coverage == "strong" and not tender_detail.coverage_summary.important_gaps:
            level = "low"
        elif coverage == "strong":
            level = "medium"
        elif coverage == "partial":
            level = "medium"
        return ProductIntelligenceOverviewRisk(
            coverage=coverage,
            level=level,
            key_signals=self._dedupe_text_values(key_signals),
            notes=self._dedupe_text_values(notes),
        )

    def _classify_intelligence_overview_coverage(
        self,
        *,
        pricing_coverage: str,
        risk_coverage: str,
    ) -> ProductIntelligenceOverviewCoverage:
        sources_available = ["pricing_intelligence"]
        sources_missing: list[str] = []
        notes: list[str] = []
        if pricing_coverage in {"strong", "partial"}:
            sources_available.append("award_price_benchmark")
        else:
            sources_missing.append("award_price_benchmark")
            notes.append(ObservableIntelligenceNotes.limited_comparability_note("benchmark historico"))
        if risk_coverage in {"strong", "partial"}:
            sources_available.append("risk_summary")
        else:
            sources_missing.append("risk_summary")
            notes.append(ObservableIntelligenceNotes.insufficient_note("coverage documental"))
        if pricing_coverage == "strong" and risk_coverage in {"strong", "partial"}:
            coverage = "strong"
        elif pricing_coverage in {"strong", "partial"} or risk_coverage in {"strong", "partial"}:
            coverage = "partial"
        else:
            coverage = "insufficient"
        return ProductIntelligenceOverviewCoverage(
            coverage=coverage,
            sources_available=sources_available,
            sources_missing=sources_missing,
            notes=self._dedupe_text_values(notes),
        )

    def _build_risk_radar_response(
        self,
        tender_detail: ProductTenderDetailResponse,
        *,
        fact_rows,
    ) -> ProductRiskRadarResponse:
        coverage_strength = tender_detail.coverage_summary.evidence_strength
        coverage_status = "incompleta"
        if coverage_strength == "high":
            coverage_status = "suficiente"
        elif coverage_strength in {"medium", "partial"} or tender_detail.coverage_summary.documents_parsed:
            coverage_status = "parcial"

        reason_codes: list[str] = []
        snippet = None
        page_from = None
        source_label = None
        for row in fact_rows:
            fact_name = str(row.fact_name or "").lower()
            if "guarantee" in fact_name or "garantia" in fact_name:
                reason_codes.append("garantia")
            elif "penalty" in fact_name or "multa" in fact_name or "penal" in fact_name:
                reason_codes.append("multa_penalidad")
            elif "evaluation" in fact_name or "criterion" in fact_name or "criterio" in fact_name:
                reason_codes.append("criterio_evaluacion")
            if not snippet and row.source_snippet:
                snippet = row.source_snippet
                page_from = row.page_from
                source_label = row.document_title
        for fact in tender_detail.key_facts:
            fact_type = (fact.fact_type or "").lower()
            if "guarantee" in fact_type or "garantia" in fact_type:
                reason_codes.append("garantia")
            elif "penalty" in fact_type or "multa" in fact_type or "penal" in fact_type:
                reason_codes.append("multa_penalidad")
            elif "evaluation" in fact_type or "criterion" in fact_type or "criterio" in fact_type:
                reason_codes.append("criterio_evaluacion")
            if not snippet and fact.snippet:
                snippet = fact.snippet
                page_from = fact.page_from
                source_label = fact.document_title
        days_to_deadline = None
        if tender_detail.published_at and tender_detail.deadline:
            days_to_deadline = max(0, int((tender_detail.deadline - tender_detail.published_at).total_seconds() // 86400))
            if days_to_deadline <= 10:
                reason_codes.append("plazo_corto")
        if tender_detail.coverage_summary.documents_pending or tender_detail.coverage_summary.extraction_completeness in {"none", "partial"}:
            reason_codes.append("evidencia_incompleta")
        reason_codes = self._dedupe_text_values(reason_codes)

        weights = {
            "plazo_corto": 22,
            "garantia": 18,
            "multa_penalidad": 18,
            "criterio_evaluacion": 14,
            "evidencia_incompleta": 24,
        }
        score = sum(weights.get(code, 10) for code in reason_codes)
        if coverage_status == "parcial":
            score += 8
        elif coverage_status == "incompleta":
            score += 18
        score = max(0, min(score, 100))
        primary_risk_type = reason_codes[0] if reason_codes else "evidencia_incompleta"
        if score >= 75:
            severity = "alta"
        elif score >= 45:
            severity = "media"
        else:
            severity = "baja"
        warnings = list(tender_detail.coverage_summary.important_gaps)
        if days_to_deadline is not None and days_to_deadline <= 10:
            warnings.append("El plazo entre publicacion y cierre es corto para una lectura comoda del expediente.")
        if not snippet:
            snippet = "No se detecto evidencia puntual suficiente; la lectura se apoya en coverage documental y faltantes visibles."
            source_label = "Coverage documental"
        item = ProductRiskRadarItem(
            tender_id=tender_detail.id,
            tender_title=tender_detail.title,
            org_name=tender_detail.org_name,
            published_at=tender_detail.published_at,
            deadline_at=tender_detail.deadline,
            risk_score=score,
            primary_risk_type=primary_risk_type,
            severity=severity,
            coverage_status=coverage_status,
            traceability=ProductRiskRadarTraceability(
                reason_codes=reason_codes or ["evidencia_incompleta"],
                best_snippet=snippet,
                source_label=source_label,
                page_from=page_from,
            ),
            warnings=self._dedupe_text_values(warnings),
        )
        return ProductRiskRadarResponse(
            fetched_at=datetime.now(UTC),
            items=[item],
            warnings=self._dedupe_text_values(warnings),
            disclaimers=[
                "Risk radar v2 resume seÃ±ales operativas observables y coverage documental; no implica fraude, corrupcion ni causalidad.",
                "Si la cobertura es parcial o incompleta, la lectura se debe tomar como exploratoria.",
            ],
        )

    def _build_competitor_concentration_response(
        self,
        *,
        tender: Tender,
        organization_name: str | None,
        window_months: int,
        benchmark: ProductAwardPriceBenchmarkResponse,
        concentration: ProductPricingConcentrationContext,
    ) -> ProductCompetitorConcentrationResponse:
        coverage = concentration.coverage
        if coverage == "high":
            level = "alta"
            data_strength = "fuerte"
        elif coverage == "medium":
            level = "media"
            data_strength = "parcial"
        else:
            level = "insuficiente"
            data_strength = "debil"
        ranking = [
            ProductCompetitorRankingItem(
                supplier_name=item.supplier,
                wins=item.awards_count,
                share=item.share_amount_pct if item.share_amount_pct else item.share_count_pct,
                last_award_at=benchmark.historical_series[index].date if index < len(benchmark.historical_series) else None,
                dominance_signal="alta" if (item.share_amount_pct if item.share_amount_pct else item.share_count_pct) >= 0.5 else "media" if (item.share_amount_pct if item.share_amount_pct else item.share_count_pct) >= 0.25 else "baja",
            )
            for index, item in enumerate(concentration.top_suppliers)
        ]
        recurring = ranking[0] if ranking else None
        org_scope = organization_name or "Universo observado"
        commercial_warnings = list(concentration.notes)
        if benchmark.coverage.coverage != "strong":
            commercial_warnings.append("La muestra comparable no es lo suficientemente fuerte como para leer estructura competitiva con alta confianza.")
        if concentration.supplier_count <= 2:
            commercial_warnings.append("El universo visible tiene pocos suppliers; la lectura de concentracion puede sobrerreaccionar.")
        product_reading = ProductCompetitorProductReading(
            historical_fact=(
                f"Se observaron {benchmark.benchmark_summary.sample_size} adjudicaciones comparables y {concentration.supplier_count} suppliers visibles."
                if benchmark.benchmark_summary.sample_size
                else "No hay adjudicaciones comparables suficientes para una lectura descriptiva fuerte."
            ),
            interpretative_signal=(
                "La concentracion observada describe reparto visible de adjudicaciones, no estructura completa de mercado."
            ),
            commercial_warning=(
                "La lectura sirve como contexto competitivo; no implica irregularidad ni coordinacion anticompetitiva por si sola."
            ),
        )
        return ProductCompetitorConcentrationResponse(
            meta=ProductCompetitorConcentrationMeta(
                generated_at=datetime.now(UTC),
                analysis_period=f"ultimos {max(1, min(window_months, 60))} meses",
                category=tender.title or "Tender",
                organization_scope=org_scope,
            ),
            concentration_summary=ProductCompetitorConcentrationSummary(
                concentration_level=level,
                recurring_winner=recurring.supplier_name if recurring else None,
                recurring_winner_share=recurring.share if recurring else 0.0,
                recurring_winner_wins=recurring.wins if recurring else 0,
                total_awards_analyzed=benchmark.benchmark_summary.sample_size,
                data_strength=data_strength,
            ),
            competitor_ranking=ranking,
            dependency_hotspots=[
                ProductDependencyHotspotItem(
                    organization=org_scope,
                    category=tender.title or "Tender",
                    top_supplier=recurring.supplier_name,
                    top_supplier_share=recurring.share,
                    warning="La concentracion observada se apoya solo en adjudicaciones comparables visibles en esta ventana.",
                )
                for recurring in ranking[:1]
            ],
            product_reading=product_reading,
            commercial_warnings=self._dedupe_text_values(commercial_warnings),
            disclaimers=[
                "La concentracion historica observada no constituye prueba de coordinacion anticompetitiva ni irregularidad.",
                "Describe solo el universo comparable visible bajo los filtros actuales y puede degradar a parcial o insuficiente.",
            ],
        )

    def _build_pricing_concentration_context(
        self,
        benchmark: ProductAwardPriceBenchmarkResponse,
    ) -> ProductPricingConcentrationContext:
        if not benchmark.historical_series:
            return ProductPricingConcentrationContext(
                coverage="insufficient",
                sample_size=0,
                supplier_count=0,
                top_1_share=0.0,
                top_3_share=0.0,
                notes=["No hay muestra historica comparable suficiente para describir concentracion."],
                top_suppliers=[],
            )

        by_supplier: dict[str, dict[str, float | int | None | str]] = {}
        total_amount = 0.0
        total_count = 0
        for item in benchmark.historical_series:
            supplier = item.supplier or "Proveedor sin nombre"
            record = by_supplier.setdefault(
                supplier,
                {
                    "supplier": supplier,
                    "awards_count": 0,
                    "amount_uyu": 0.0,
                },
            )
            record["awards_count"] = int(record["awards_count"] or 0) + 1
            if item.award_price is not None:
                record["amount_uyu"] = float(record["amount_uyu"] or 0.0) + float(item.award_price)
                total_amount += float(item.award_price)
            total_count += 1

        ranked = sorted(
            by_supplier.values(),
            key=lambda row: (float(row["amount_uyu"] or 0.0), int(row["awards_count"] or 0)),
            reverse=True,
        )
        top_suppliers = [
            ProductPricingConcentrationTopSupplier(
                supplier=str(row["supplier"]),
                awards_count=int(row["awards_count"] or 0),
                amount_uyu=float(row["amount_uyu"] or 0.0) if total_amount else None,
                share_amount_pct=(float(row["amount_uyu"] or 0.0) / total_amount) if total_amount else 0.0,
                share_count_pct=(int(row["awards_count"] or 0) / total_count) if total_count else 0.0,
            )
            for row in ranked[:5]
        ]
        top_1_share = top_suppliers[0].share_amount_pct if top_suppliers else 0.0
        top_3_share = sum(item.share_amount_pct for item in top_suppliers[:3])
        if total_count < 3 or len(ranked) < 2:
            coverage = "insufficient"
        elif top_1_share >= 0.6 or top_3_share >= 0.9:
            coverage = "high"
        else:
            coverage = "medium"

        notes = []
        if coverage == "high":
            notes.append("La muestra comparable esta concentrada en pocos suppliers visibles.")
        elif coverage == "medium":
            notes.append("La muestra comparable muestra concentracion descriptiva moderada.")
        else:
            notes.append("La muestra comparable es demasiado chica para leer concentracion con confianza.")

        return ProductPricingConcentrationContext(
            coverage=coverage,
            sample_size=total_count,
            supplier_count=len(ranked),
            top_1_share=top_1_share,
            top_3_share=top_3_share,
            notes=notes,
            top_suppliers=top_suppliers,
        )

    def _classify_pricing_intelligence_confidence(
        self,
        *,
        benchmark_coverage: str,
        import_coverage: str,
        benchmark_sample_size: int,
        import_sample_size: int,
    ) -> str:
        if benchmark_coverage == "strong" and benchmark_sample_size >= 5:
            if import_coverage in {"strong", "partial"}:
                return "strong"
            return "partial"
        if benchmark_coverage == "partial" or import_coverage == "partial":
            return "partial"
        if import_coverage == "strong" and import_sample_size >= 2:
            return "partial"
        return "insufficient"

    def _collect_import_context_from_text(
        self,
        *,
        snippet: str | None,
        document_id: str,
        page: int | None,
        observed_at: datetime | None,
        source_url: str | None,
        source_type: str,
        matched_terms: set[str],
        ncm_codes: set[str],
        origin_countries: set[str],
        incoterms: set[str],
        candidates: list[_ImportCostReferenceCandidate],
        seen_reference_signatures: set[tuple[str, int | None, float, str | None]],
    ) -> None:
        text = (snippet or "").strip()
        if not text:
            return
        normalized = self._normalize_import_context_text(text)
        local_matched_terms: set[str] = set()
        local_ncm_codes: set[str] = set()
        local_incoterms: set[str] = set()
        local_origin_countries: set[str] = set()

        for keyword in IMPORT_CONTEXT_KEYWORDS:
            if keyword in normalized:
                local_matched_terms.add(keyword)
        for raw_ncm in IMPORT_NCM_PATTERN.findall(text):
            cleaned = raw_ncm.replace("-", ".")
            if "." not in cleaned:
                cleaned = f"{cleaned[:4]}.{cleaned[4:6]}.{cleaned[6:8]}"
            local_ncm_codes.add(cleaned)
            local_matched_terms.add("ncm")
        for incoterm in IMPORT_CONTEXT_INCOTERMS:
            if re.search(rf"\b{incoterm}\b", text, flags=re.IGNORECASE):
                local_incoterms.add(incoterm)
                local_matched_terms.add(incoterm.lower())
        for pattern, display in IMPORT_CONTEXT_COUNTRIES.items():
            if pattern in normalized:
                local_origin_countries.add(display)
                local_matched_terms.add("origen")

        matched_terms.update(local_matched_terms)
        ncm_codes.update(local_ncm_codes)
        incoterms.update(local_incoterms)
        origin_countries.update(local_origin_countries)

        is_import_context = bool(
            local_ncm_codes
            or local_incoterms
            or local_origin_countries
            or local_matched_terms
        )
        if not is_import_context:
            return

        detected_origin = next(iter(sorted(local_origin_countries)), None)
        detected_incoterm = next(iter(sorted(local_incoterms)), None)
        for pattern in IMPORT_USD_PATTERNS:
            for match in pattern.finditer(text):
                amount = self._parse_import_amount(match.group(1))
                if amount is None:
                    continue
                signature = (document_id, page, amount, detected_incoterm)
                if signature in seen_reference_signatures:
                    continue
                seen_reference_signatures.add(signature)
                candidates.append(
                    _ImportCostReferenceCandidate(
                        reference_value=amount,
                        currency="USD",
                        incoterm=detected_incoterm,
                        origin_country=detected_origin,
                        document_id=document_id,
                        page=page,
                        snippet=text,
                        source_type=source_type,
                        observed_at=observed_at,
                        source_url=source_url,
                    )
                )

    def _classify_import_cost_confidence(
        self,
        *,
        sample_size: int,
        parsed_documents: int,
        has_ncm: bool,
        has_origin: bool,
        has_incoterm: bool,
    ) -> str:
        if parsed_documents == 0 or sample_size == 0:
            return "insufficient"
        if sample_size >= 2 and has_ncm and has_origin and has_incoterm:
            return "strong"
        return "partial"

    def _normalize_import_context_text(self, value: str) -> str:
        normalized = re.sub(r"\s+", " ", value.lower()).strip()
        return normalized

    def _parse_import_amount(self, raw_value: str | None) -> float | None:
        if not raw_value:
            return None
        digits = str(raw_value).strip()
        if not digits:
            return None
        cleaned = digits.replace(" ", "")
        if "," in cleaned and "." in cleaned:
            if cleaned.rfind(",") > cleaned.rfind("."):
                cleaned = cleaned.replace(".", "").replace(",", ".")
            else:
                cleaned = cleaned.replace(",", "")
        elif "." in cleaned:
            parts = cleaned.split(".")
            if len(parts) == 2 and len(parts[1]) == 3:
                cleaned = "".join(parts)
        elif "," in cleaned:
            parts = cleaned.split(",")
            if len(parts) == 2 and len(parts[1]) == 3:
                cleaned = "".join(parts)
            else:
                cleaned = cleaned.replace(".", "").replace(",", ".")
        try:
            parsed = float(cleaned)
        except ValueError:
            return None
        if parsed <= 0:
            return None
        return parsed

    def _is_product_rubro(self, value: str | None) -> bool:
        if not value:
            return False
        # Avoid surfacing procurement method codes as if they were product-grade rubros.
        return len(value.strip()) > 3 and " " in value.strip()

    def _classify_award_benchmark_coverage(
        self,
        *,
        sample_size: int,
        query_tokens: set[str],
        same_org_count: int,
        strong_overlap_count: int,
    ) -> str:
        if sample_size < 2:
            return "insufficient"
        if query_tokens and sample_size >= 5 and same_org_count >= 3 and strong_overlap_count >= 3:
            return "strong"
        return "partial"

    def _award_benchmark_tokens(self, value: str | None) -> set[str]:
        normalized = re.sub(r"[^a-z0-9áéíóúñü ]+", " ", (value or "").lower())
        return {
            token
            for token in normalized.split()
            if len(token) >= 4 and token not in AWARD_BENCHMARK_STOP_WORDS
        }

    def _normalize_benchmark_name(self, value: str | None) -> str:
        if not value:
            return ""
        return " ".join(str(value).upper().split())

    def _dedupe_text_values(self, values: list[str]) -> list[str]:
        return ObservableIntelligenceBuilder.dedupe_text_values(values)

    def _normalize_rut(self, value: str | None) -> str:
        if not value:
            return ""
        return "".join(ch for ch in str(value) if ch.isdigit())

    def _get_procurement_type_taxonomy(self) -> ProductTaxonomyTreeResponse:
        with self._session_manager.session() as session:
            rows = session.execute(
                select(Tender.procurement_method)
                .where(Tender.procurement_method.is_not(None))
                .distinct()
                .order_by(Tender.procurement_method.asc())
            ).all()

        return ProductTaxonomyTreeResponse(
            nodes=[
                ProductTaxonomyNode(
                    id=f"procurement_type:{self._slugify_node_id(row.procurement_method)}",
                    code=row.procurement_method,
                    label=row.procurement_method,
                    parent_id=None,
                    children_count=0,
                )
                for row in rows
                if row.procurement_method
            ]
        )

    def _get_org_hierarchy_taxonomy(self) -> ProductTaxonomyTreeResponse:
        org_name_expr = self._organization_name_subquery()
        with self._session_manager.session() as session:
            rows = session.execute(
                select(org_name_expr.label("org_name"))
                .select_from(Tender)
                .where(org_name_expr.is_not(None))
                .distinct()
                .order_by(org_name_expr.asc())
            ).all()

        return ProductTaxonomyTreeResponse(
            nodes=[
                ProductTaxonomyNode(
                    id=f"org_hierarchy:{self._slugify_node_id(row.org_name)}",
                    code=row.org_name,
                    label=row.org_name,
                    parent_id=None,
                    children_count=0,
                )
                for row in rows
                if row.org_name
            ]
        )

    def _slugify_node_id(self, value: str | None) -> str:
        if not value:
            return "unknown"
        cleaned = "".join(ch.lower() if ch.isalnum() else "-" for ch in value)
        while "--" in cleaned:
            cleaned = cleaned.replace("--", "-")
        return cleaned.strip("-") or "unknown"
