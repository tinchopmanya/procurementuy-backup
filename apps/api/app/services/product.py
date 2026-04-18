from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta
import re
from statistics import median
import uuid

from sqlalchemy import and_, case, func, or_, select

from app.schemas.product import (
    ProductAwardPriceBenchmarkActions,
    ProductAwardPriceBenchmarkCoverage,
    ProductAwardPriceBenchmarkResponse,
    ProductAwardPriceBenchmarkSeriesItem,
    ProductAwardPriceBenchmarkSummary,
    ProductCodeLabelOption,
    ProductCompetitorConcentrationActions,
    ProductCompetitorConcentrationCoverage,
    ProductCompetitorConcentrationResponse,
    ProductCompetitorConcentrationSummary,
    ProductCompetitorConcentrationTopSupplierItem,
    ProductDocumentAskResponse,
    ProductDocumentEvidenceItem,
    ProductDocumentKeyFactItem,
    ProductDocumentSummaryResponse,
    ProductFilterOption,
    ProductFilterOptionsResponse,
    ProductRiskRadarActions,
    ProductRiskRadarCoverage,
    ProductRiskRadarEvidenceItem,
    ProductRiskRadarResponse,
    ProductRiskRadarSignalItem,
    ProductRiskRadarSummary,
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
from app.services.supplier import SupplierQueryService, collect_tender_enrichment_map
from app.services.workspace import WorkspaceContext
from procurement_db.models import Document, DocumentPageText, DocumentSegment, EntityIdentifier, SupplierAwardHistory, SupplierView, ExtractedFact, Tender, TenderScore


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
        *,
        tender_id: str | None,
        organization_name: str | None,
        supplier_tax_id: str | None,
        window_months: int,
        workspace_context: WorkspaceContext,
    ) -> ProductAwardPriceBenchmarkResponse:
        del workspace_context
        if not tender_id and not organization_name:
            raise LookupError("award benchmark requires tender_id or organization_name")

        normalized_supplier_tax_id = self._normalize_rut(supplier_tax_id)
        effective_window = max(1, min(window_months, 60))
        cutoff_at = datetime.now(UTC) - timedelta(days=30 * effective_window)

        with self._session_manager.session() as session:
            tender: Tender | None = None
            tender_title: str | None = None
            if tender_id:
                tender = self._get_tender(session, tender_id)
                tender_title = tender.title

            effective_org_name = organization_name
            if not effective_org_name and tender is not None:
                effective_org_name = self._load_organization_name(session, tender.id)

            normalized_org_name = self._normalize_name(effective_org_name)
            rows = session.scalars(
                select(SupplierAwardHistory)
                .where(
                    SupplierAwardHistory.amount_uyu.is_not(None),
                    or_(
                        SupplierAwardHistory.award_date.is_(None),
                        SupplierAwardHistory.award_date >= cutoff_at,
                    ),
                )
                .order_by(SupplierAwardHistory.award_date.desc().nullslast(), SupplierAwardHistory.created_at.desc())
            ).all()

        filtered_rows = [
            row
            for row in rows
            if (
                not normalized_org_name
                or self._normalize_name(row.buyer_name) == normalized_org_name
                or self._normalize_name(row.buyer_normalized_name) == normalized_org_name
            )
            and (not normalized_supplier_tax_id or self._normalize_rut(row.supplier_tax_id) == normalized_supplier_tax_id)
        ]

        prices = [float(row.amount_uyu) for row in filtered_rows if row.amount_uyu is not None]
        sample_size = len(prices)
        confidence, comparability = self._classify_award_benchmark_confidence(
            sample_size=sample_size,
            organization_filter_applied=bool(normalized_org_name),
        )
        latest = filtered_rows[0] if filtered_rows else None
        warnings = self._award_benchmark_warnings(
            sample_size=sample_size,
            organization_filter_applied=bool(normalized_org_name),
            supplier_filter_applied=bool(normalized_supplier_tax_id),
        )

        return ProductAwardPriceBenchmarkResponse(
            meta={
                "generated_at": datetime.now(UTC).isoformat(),
                "currency": "UYU",
                "tender_id": tender_id,
                "tender_title": tender_title,
                "organization_scope": effective_org_name or "Sin filtro de organismo",
                "window_months": effective_window,
                "criteria_label": tender_title or effective_org_name or "Benchmark histórico de adjudicaciones",
            },
            benchmark_summary=ProductAwardPriceBenchmarkSummary(
                sample_size=sample_size,
                min_price_uyu=min(prices) if prices else None,
                median_price_uyu=median(prices) if prices else None,
                average_price_uyu=(sum(prices) / sample_size) if prices else None,
                max_price_uyu=max(prices) if prices else None,
                latest_price_uyu=float(latest.amount_uyu) if latest and latest.amount_uyu is not None else None,
                latest_award_at=latest.award_date if latest else None,
                latest_supplier=latest.supplier_name if latest else None,
                latest_organization=latest.buyer_name if latest else None,
                confidence=confidence,
            ),
            historical_series=[
                ProductAwardPriceBenchmarkSeriesItem(
                    award_id=row.award_id,
                    ocid=row.ocid,
                    date=row.award_date,
                    award_price_uyu=float(row.amount_uyu) if row.amount_uyu is not None else None,
                    supplier=row.supplier_name,
                    supplier_tax_id=row.supplier_tax_id,
                    organization=row.buyer_name,
                    source_url=row.source_url or row.award_document_url,
                )
                for row in filtered_rows[:20]
            ],
            coverage=ProductAwardPriceBenchmarkCoverage(
                confidence=confidence,
                comparability=comparability,
                organization_filter_applied=bool(normalized_org_name),
                supplier_filter_applied=bool(normalized_supplier_tax_id),
                window_months=effective_window,
                sample_size=sample_size,
                sample_size_threshold=5,
                basis=[
                    basis
                    for basis in [
                        "award_history.amount_uyu",
                        "buyer_name exacto" if normalized_org_name else None,
                        "supplier_tax_id exacto" if normalized_supplier_tax_id else None,
                        f"ventana_{effective_window}_meses",
                    ]
                    if basis
                ],
            ),
            warnings=warnings,
            disclaimers=[
                "Benchmark historico observado: no implica precio optimo universal.",
                "La comparabilidad depende del contexto del llamado y no reemplaza lectura documental.",
                "Esta V1 no es un pricing engine ni una prediccion exacta.",
            ],
            actions=ProductAwardPriceBenchmarkActions(
                tender_href=f"/product-v2/#/tender/{tender_id}" if tender_id else None,
                supplier_href=f"/supplier-v2/?rut={normalized_supplier_tax_id}" if normalized_supplier_tax_id else None,
            ),
        )

    def get_risk_radar(
        self,
        *,
        tender_id: str,
        workspace_context: WorkspaceContext,
    ) -> ProductRiskRadarResponse:
        del workspace_context
        with self._session_manager.session() as session:
            tender = self._get_tender(session, tender_id)
            organization_name = self._load_organization_name(session, tender.id)
            documents = session.scalars(
                select(Document)
                .where(Document.tender_id == tender.id)
                .order_by(Document.downloaded_at.desc(), Document.created_at.desc())
            ).all()
            facts = session.scalars(
                select(ExtractedFact)
                .join(Document, Document.id == ExtractedFact.document_id)
                .where(Document.tender_id == tender.id)
                .order_by(ExtractedFact.confidence.desc(), ExtractedFact.created_at.asc())
            ).all()

        parsed_documents = [document for document in documents if document.text_extraction_status in {"completed", "completed_partial"}]
        coverage_status, extraction_completeness = self._classify_risk_radar_coverage(
            documents_total=len(documents),
            documents_parsed=len(parsed_documents),
            facts_count=len(facts),
        )

        risk_signals: list[ProductRiskRadarSignalItem] = []
        evidence_items: list[ProductRiskRadarEvidenceItem] = []
        warnings: list[str] = []

        signal_defs = [
            ("plazo_corto", "Plazo corto para preparar oferta", self._build_deadline_signal(tender)),
            ("garantia", "Garantia detectada", self._build_fact_signal(documents, facts, "guarantee_amount", "guarantee_type")),
            ("multa_penalidad", "Penalidades o multas detectadas", self._build_fact_signal(documents, facts, "penalty_clause")),
            ("criterio_evaluacion", "Criterio de evaluacion sensible", self._build_fact_signal(documents, facts, "evaluation_criterion")),
        ]

        analyzed_signal_types: list[str] = []
        missing_signal_types: list[str] = []
        for signal_type, title, result in signal_defs:
            analyzed_signal_types.append(signal_type)
            if result is None:
                missing_signal_types.append(signal_type)
                continue
            signal, evidence = self._materialize_risk_signal(
                signal_type=signal_type,
                title=title,
                result=result,
            )
            risk_signals.append(signal)
            evidence_items.extend(evidence)

        if coverage_status != "sufficient":
            risk_signals.append(
                ProductRiskRadarSignalItem(
                    signal_type="cobertura_documental",
                    title="Cobertura documental limitada",
                    severity="medium" if documents else "insufficient",
                    status="observed",
                    summary=(
                        "La cobertura documental es parcial; las senales observadas pueden ser incompletas."
                        if documents
                        else "No hay documentos visibles suficientes para sostener un analisis de riesgo confiable."
                    ),
                    evidence_ids=[],
                )
            )
            warnings.append(
                "La cobertura documental es parcial o incompleta; el radar no puede descartar riesgos no extraidos."
            )

        if not documents:
            warnings.append("No hay documentos visibles para este tender en el contrato actual.")
        elif not parsed_documents:
            warnings.append("Hay documentos visibles, pero ninguno aparece parseado en la cobertura actual.")

        if not risk_signals:
            risk_level = "insufficient" if coverage_status != "sufficient" else "low"
        else:
            severity_order = {"insufficient": 3, "high": 2, "medium": 1, "low": 0}
            risk_level = max(risk_signals, key=lambda item: severity_order.get(item.severity, -1)).severity

        return ProductRiskRadarResponse(
            meta={
                "generated_at": datetime.now(UTC).isoformat(),
                "tender_id": tender.external_id,
                "tender_title": tender.title,
                "organization_name": organization_name,
            },
            risk_summary=ProductRiskRadarSummary(
                level=risk_level,
                observed_signals=len([item for item in risk_signals if item.status == "observed"]),
                high_signals=len([item for item in risk_signals if item.severity == "high"]),
                medium_signals=len([item for item in risk_signals if item.severity == "medium"]),
                low_signals=len([item for item in risk_signals if item.severity == "low"]),
            ),
            risk_signals=risk_signals,
            evidence=evidence_items,
            coverage=ProductRiskRadarCoverage(
                status=coverage_status,
                documents_total=len(documents),
                documents_parsed=len(parsed_documents),
                extraction_completeness=extraction_completeness,
                analyzed_signal_types=analyzed_signal_types,
                missing_signal_types=missing_signal_types,
            ),
            warnings=warnings,
            disclaimers=[
                "El radar muestra senales operativas observadas; no prueba fraude ni causalidad.",
                "Sin cobertura documental suficiente, el radar degrada a warnings en lugar de inventar conclusiones.",
            ],
            actions=ProductRiskRadarActions(
                tender_href=f"/product-v2/#/tender/{tender.external_id}",
                evidence_href=f"/product-v2/#/tender/{tender.external_id}?section=evidence",
                graph_href=f"/graph-v1/?tender_id={tender.external_id}",
            ),
        )

    def get_competitor_concentration(
        self,
        *,
        tender_id: str | None,
        organization_name: str | None,
        window_months: int,
        workspace_context: WorkspaceContext,
    ) -> ProductCompetitorConcentrationResponse:
        del workspace_context
        if not tender_id and not organization_name:
            raise LookupError("competitor concentration requires tender_id or organization_name")

        effective_window = max(1, min(window_months, 60))
        cutoff_at = datetime.now(UTC) - timedelta(days=30 * effective_window)

        with self._session_manager.session() as session:
            tender: Tender | None = None
            tender_title: str | None = None
            if tender_id:
                tender = self._get_tender(session, tender_id)
                tender_title = tender.title

            effective_org_name = organization_name
            if not effective_org_name and tender is not None:
                effective_org_name = self._load_organization_name(session, tender.id)
            normalized_org_name = self._normalize_name(effective_org_name)

            awards = session.scalars(
                select(SupplierAwardHistory)
                .where(
                    or_(
                        SupplierAwardHistory.award_date.is_(None),
                        SupplierAwardHistory.award_date >= cutoff_at,
                    )
                )
                .order_by(SupplierAwardHistory.award_date.desc().nullslast(), SupplierAwardHistory.created_at.desc())
            ).all()

            filtered_awards = [
                award
                for award in awards
                if not normalized_org_name
                or self._normalize_name(award.buyer_name) == normalized_org_name
                or self._normalize_name(award.buyer_normalized_name) == normalized_org_name
            ]

            supplier_bindings = self._load_competitor_supplier_bindings(session, filtered_awards)

        grouped: dict[str, dict] = {}
        awards_with_amount = 0
        total_amount_uyu = 0.0
        for award in filtered_awards:
            supplier_tax_id = self._normalize_rut(award.supplier_tax_id)
            supplier_key = supplier_tax_id or self._normalize_name(award.supplier_name) or f"award:{award.id}"
            binding = supplier_bindings.get(supplier_key, {})
            current = grouped.setdefault(
                supplier_key,
                {
                    "supplier_view_id": binding.get("supplier_view_id"),
                    "entity_id": binding.get("entity_id"),
                    "supplier_tax_id": supplier_tax_id or None,
                    "supplier_name": binding.get("supplier_name") or award.supplier_name or supplier_tax_id or "Proveedor sin nombre",
                    "awards_count": 0,
                    "amount_uyu": 0.0,
                    "latest_award_at": None,
                    "latest_source_url": None,
                },
            )
            current["awards_count"] += 1
            if award.amount_uyu is not None:
                awards_with_amount += 1
                amount_uyu = float(award.amount_uyu)
                current["amount_uyu"] += amount_uyu
                total_amount_uyu += amount_uyu
            if current["latest_award_at"] is None or (award.award_date and award.award_date > current["latest_award_at"]):
                current["latest_award_at"] = award.award_date
                current["latest_source_url"] = award.source_url or award.award_document_url

        total_awards = len(filtered_awards)
        supplier_count = len(grouped)
        awards_without_amount = total_awards - awards_with_amount
        metric_basis = "amount" if total_amount_uyu > 0 else "count"

        top_suppliers = sorted(
            grouped.values(),
            key=lambda item: (
                item["amount_uyu"] if total_amount_uyu > 0 else item["awards_count"],
                item["awards_count"],
            ),
            reverse=True,
        )

        for item in top_suppliers:
            item["share_count_pct"] = (item["awards_count"] / total_awards) if total_awards else None
            item["share_amount_pct"] = (item["amount_uyu"] / total_amount_uyu) if total_amount_uyu > 0 else None

        top_1_share = self._supplier_share_sum(top_suppliers, metric_basis=metric_basis, count=1)
        top_3_share = self._supplier_share_sum(top_suppliers, metric_basis=metric_basis, count=3)
        top_5_share = self._supplier_share_sum(top_suppliers, metric_basis=metric_basis, count=5)
        level = self._classify_concentration_level(
            total_awards=total_awards,
            supplier_count=supplier_count,
            top_1_share=top_1_share,
            top_3_share=top_3_share,
        )
        coverage_status = "sufficient" if total_awards >= 5 and supplier_count >= 3 else "partial" if total_awards > 0 else "insufficient"
        amount_coverage_ratio = (awards_with_amount / total_awards) if total_awards else 0.0
        warnings = self._competitor_concentration_warnings(
            total_awards=total_awards,
            supplier_count=supplier_count,
            amount_coverage_ratio=amount_coverage_ratio,
            organization_filter_applied=bool(normalized_org_name),
        )

        return ProductCompetitorConcentrationResponse(
            meta={
                "generated_at": datetime.now(UTC).isoformat(),
                "tender_id": tender_id,
                "tender_title": tender_title,
                "organization_scope": effective_org_name or "Sin filtro de organismo",
                "window_months": effective_window,
            },
            concentration_summary=ProductCompetitorConcentrationSummary(
                level=level,
                metric_basis=metric_basis,
                total_awards_considered=total_awards,
                total_amount_uyu=total_amount_uyu if total_amount_uyu > 0 else None,
                supplier_count=supplier_count,
                top_1_share=top_1_share,
                top_3_share=top_3_share,
                top_5_share=top_5_share,
            ),
            top_suppliers=[
                ProductCompetitorConcentrationTopSupplierItem(
                    supplier_view_id=item["supplier_view_id"],
                    entity_id=item["entity_id"],
                    supplier_tax_id=item["supplier_tax_id"],
                    supplier_name=item["supplier_name"],
                    awards_count=item["awards_count"],
                    amount_uyu=item["amount_uyu"] if total_amount_uyu > 0 else None,
                    share_amount_pct=item["share_amount_pct"],
                    share_count_pct=item["share_count_pct"],
                    latest_award_at=item["latest_award_at"],
                    latest_source_url=item["latest_source_url"],
                )
                for item in top_suppliers[:10]
            ],
            coverage=ProductCompetitorConcentrationCoverage(
                status=coverage_status if level != "insufficient" else "insufficient",
                window_months=effective_window,
                organization_filter_applied=bool(normalized_org_name),
                amount_coverage_ratio=amount_coverage_ratio,
                awards_with_amount=awards_with_amount,
                awards_without_amount=awards_without_amount,
            ),
            warnings=warnings,
            disclaimers=[
                "La concentracion observada describe adjudicaciones historicas; no implica colusion ni irregularidad.",
                "Sin filtro de organismo o con muestra chica, la lectura debe tomarse como referencia descriptiva y no concluyente.",
            ],
            actions=ProductCompetitorConcentrationActions(
                product_href=f"/product-v2/#/tender/{tender_id}" if tender_id else None,
                graph_href=f"/graph-v1/?tender_id={tender_id}" if tender_id else None,
            ),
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

    def _is_product_rubro(self, value: str | None) -> bool:
        if not value:
            return False
        # Avoid surfacing procurement method codes as if they were product-grade rubros.
        return len(value.strip()) > 3 and " " in value.strip()

    def _normalize_rut(self, value: str | None) -> str:
        if not value:
            return ""
        return "".join(ch for ch in str(value) if ch.isdigit())

    def _normalize_name(self, value: str | None) -> str:
        if not value:
            return ""
        return " ".join(str(value).strip().upper().split())

    def _classify_award_benchmark_confidence(
        self,
        *,
        sample_size: int,
        organization_filter_applied: bool,
    ) -> tuple[str, str]:
        if sample_size == 0:
            return "insufficient", "insufficient"
        if organization_filter_applied and sample_size >= 5:
            return "strong", "organization_scoped"
        if sample_size >= 3:
            return "partial", "contextual"
        return "insufficient", "thin_sample"

    def _award_benchmark_warnings(
        self,
        *,
        sample_size: int,
        organization_filter_applied: bool,
        supplier_filter_applied: bool,
    ) -> list[str]:
        warnings: list[str] = []
        if sample_size == 0:
            warnings.append("No hay adjudicaciones observadas que cumplan el criterio actual.")
            return warnings
        if sample_size < 5:
            warnings.append("La muestra historica es chica; usar el benchmark solo como referencia orientativa.")
        if not organization_filter_applied:
            warnings.append("No hay filtro exacto de organismo; la comparabilidad queda mas debil.")
        if supplier_filter_applied:
            warnings.append("El filtro por supplier achica la muestra y puede volverla menos representativa.")
        return warnings

    def _classify_risk_radar_coverage(
        self,
        *,
        documents_total: int,
        documents_parsed: int,
        facts_count: int,
    ) -> tuple[str, str]:
        if documents_total == 0:
            return "insufficient", "none"
        if documents_parsed == 0:
            return "insufficient", "low"
        if documents_parsed < documents_total or facts_count == 0:
            return "partial", "partial"
        return "sufficient", "high"

    def _build_deadline_signal(self, tender: Tender) -> dict | None:
        if tender.published_at is None or tender.closing_at is None:
            return None
        lead_days = max(0, int((tender.closing_at - tender.published_at).total_seconds() // 86400))
        if lead_days > 14:
            return None
        severity = "high" if lead_days <= 7 else "medium"
        return {
            "severity": severity,
            "summary": f"El plazo entre publicacion y cierre es de {lead_days} dias corridos.",
            "evidence": [
                {
                    "label": "Metadata del tender",
                    "snippet": f"Publicado {tender.published_at.date()} y cierre {tender.closing_at.date()}.",
                    "document_id": None,
                    "document_title": None,
                    "page_from": None,
                    "page_to": None,
                    "source_label": "Metadata tender",
                    "source_url": None,
                    "evidence_kind": "tender_dates",
                }
            ],
        }

    def _build_fact_signal(self, documents: list[Document], facts: list[ExtractedFact], *fact_names: str) -> dict | None:
        matching = [fact for fact in facts if fact.fact_name in fact_names]
        if not matching:
            return None
        strongest = matching[0]
        severity = "high" if strongest.fact_name == "penalty_clause" else "medium"
        summary = {
            "guarantee_amount": "Se detecto una referencia a garantia economica o de mantenimiento de oferta.",
            "guarantee_type": "Se detecto una garantia exigida en el pliego.",
            "penalty_clause": "Se detecto una clausula de multas, penalidades o rescision.",
            "evaluation_criterion": "Se detecto un criterio de evaluacion que conviene revisar manualmente.",
        }.get(strongest.fact_name, "Se detecto una señal operativa relevante en la documentacion.")
        return {
            "severity": severity,
            "summary": summary,
            "evidence": [
                self._fact_to_risk_evidence(documents, fact)
                for fact in matching[:3]
            ],
        }

    def _fact_to_risk_evidence(self, documents: list[Document], fact: ExtractedFact) -> dict:
        document = next((item for item in documents if item.id == fact.document_id), None)
        return {
            "label": SUMMARY_FACT_LABELS.get(fact.fact_name, fact.fact_name),
            "snippet": self._compact_page_snippet(fact.source_snippet, limit=220),
            "document_id": str(fact.document_id),
            "document_title": document.title if document else None,
            "page_from": fact.page_from,
            "page_to": fact.page_to,
            "source_label": document.document_type if document else "document",
            "source_url": document.source_url if document else None,
            "evidence_kind": "extracted_fact",
        }

    def _materialize_risk_signal(
        self,
        *,
        signal_type: str,
        title: str,
        result: dict,
    ) -> tuple[ProductRiskRadarSignalItem, list[ProductRiskRadarEvidenceItem]]:
        evidence_ids: list[str] = []
        evidence_items: list[ProductRiskRadarEvidenceItem] = []
        for index, evidence in enumerate(result.get("evidence", []), start=1):
            evidence_id = f"{signal_type}:{index}"
            evidence_ids.append(evidence_id)
            evidence_items.append(
                ProductRiskRadarEvidenceItem(
                    evidence_id=evidence_id,
                    signal_type=signal_type,
                    label=evidence.get("label") or title,
                    snippet=evidence.get("snippet"),
                    document_id=evidence.get("document_id"),
                    document_title=evidence.get("document_title"),
                    page_from=evidence.get("page_from"),
                    page_to=evidence.get("page_to"),
                    source_label=evidence.get("source_label"),
                    source_url=evidence.get("source_url"),
                    evidence_kind=evidence.get("evidence_kind") or "context",
                )
            )
        return (
            ProductRiskRadarSignalItem(
                signal_type=signal_type,
                title=title,
                severity=result.get("severity") or "medium",
                status="observed",
                summary=result.get("summary") or title,
                evidence_ids=evidence_ids,
            ),
            evidence_items,
        )

    def _load_competitor_supplier_bindings(self, session, awards: list[SupplierAwardHistory]) -> dict[str, dict[str, str | None]]:
        tax_ids = sorted({self._normalize_rut(award.supplier_tax_id) for award in awards if self._normalize_rut(award.supplier_tax_id)})
        if not tax_ids:
            return {}
        rows = session.execute(
            select(
                SupplierView.id,
                SupplierView.entity_id,
                SupplierView.supplier_tax_id,
                SupplierView.canonical_name,
                EntityIdentifier.normalized_value,
            )
            .select_from(SupplierView)
            .join(
                EntityIdentifier,
                and_(
                    EntityIdentifier.entity_id == SupplierView.entity_id,
                    EntityIdentifier.scheme_code == "rut_uy",
                    EntityIdentifier.is_active.is_(True),
                ),
                isouter=True,
            )
            .where(
                or_(
                    SupplierView.supplier_tax_id.in_(tax_ids),
                    EntityIdentifier.normalized_value.in_(tax_ids),
                )
            )
        ).all()
        bindings: dict[str, dict[str, str | None]] = {}
        for row in rows:
            for key in {self._normalize_rut(row.supplier_tax_id), self._normalize_rut(row.normalized_value)}:
                if not key:
                    continue
                bindings[key] = {
                    "supplier_view_id": str(row.id),
                    "entity_id": str(row.entity_id),
                    "supplier_name": row.canonical_name,
                }
        return bindings

    def _supplier_share_sum(self, items: list[dict], *, metric_basis: str, count: int) -> float | None:
        selected = items[:count]
        if not selected:
            return None
        if metric_basis == "amount":
            shares = [item.get("share_amount_pct") for item in selected if item.get("share_amount_pct") is not None]
        else:
            shares = [item.get("share_count_pct") for item in selected if item.get("share_count_pct") is not None]
        return sum(shares) if shares else None

    def _classify_concentration_level(
        self,
        *,
        total_awards: int,
        supplier_count: int,
        top_1_share: float | None,
        top_3_share: float | None,
    ) -> str:
        if total_awards < 5 or supplier_count < 3:
            return "insufficient"
        top1 = float(top_1_share or 0.0)
        top3 = float(top_3_share or 0.0)
        if top1 >= 0.6 or top3 >= 0.85:
            return "high"
        if top1 >= 0.4 or top3 >= 0.65:
            return "medium"
        return "low"

    def _competitor_concentration_warnings(
        self,
        *,
        total_awards: int,
        supplier_count: int,
        amount_coverage_ratio: float,
        organization_filter_applied: bool,
    ) -> list[str]:
        warnings: list[str] = []
        if total_awards == 0:
            warnings.append("No hay adjudicaciones observadas para el criterio actual.")
            return warnings
        if total_awards < 5 or supplier_count < 3:
            warnings.append("La muestra es chica para inferir una lectura robusta de concentracion.")
        if not organization_filter_applied:
            warnings.append("No hay filtro exacto de organismo; la lectura mezcla universos mas amplios.")
        if amount_coverage_ratio < 0.8:
            warnings.append("Una parte relevante de las adjudicaciones no tiene monto normalizado; la concentracion por monto es parcial.")
        return warnings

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
