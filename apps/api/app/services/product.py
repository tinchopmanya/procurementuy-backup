from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time
import re
import uuid

from sqlalchemy import and_, func, or_, select

from app.schemas.product import (
    ProductCodeLabelOption,
    ProductDocumentAskResponse,
    ProductDocumentEvidenceItem,
    ProductDocumentKeyFactItem,
    ProductDocumentSummaryResponse,
    ProductFilterOption,
    ProductFilterOptionsResponse,
    ProductSupplierEvidenceSummary,
    ProductSupplierProfileResponse,
    ProductSupplierRecentAwardItem,
    ProductSupplierRegistrationStatus,
    ProductSupplierRegistrations,
    ProductSupplierTopOrgItem,
    ProductSupplierTopRubroItem,
    ProductTaxonomyNode,
    ProductTaxonomyTreeResponse,
    ProductTenderDetailResponse,
    ProductTenderDocumentItem,
    ProductTenderListItem,
    ProductTenderListQuery,
    ProductTenderListResponse,
    ProductTenderScore,
    ProductTenderSupplierSummary,
)
from app.services.supplier import SupplierQueryService, collect_tender_enrichment_map
from app.services.workspace import WorkspaceContext
from procurement_db.models import Document, DocumentPageText, DocumentSegment, ExtractedFact, Tender, TenderScore


SUMMARY_FACT_LABELS = {
    "organismo": "Organismo",
    "award_supplier_name": "Proveedor detectado",
    "award_supplier_tax_id": "RUT detectado",
    "supplier_name": "Proveedor mencionado",
    "supplier_tax_id": "RUT mencionado",
    "amount_reference": "Monto referenciado",
    "opening_date": "Fecha relevante",
    "deadline": "Fecha relevante",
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
    heading_hint: str | None = None
    evidence_type: str | None = None
    segment_type: str | None = None
    generic_penalty: float = 0.0
    structural_score: float = 0.0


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
            documents = session.scalars(
                select(Document)
                .where(Document.tender_id == tender.id)
                .order_by(Document.downloaded_at.desc(), Document.created_at.desc())
            ).all()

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
            supplier_summary=self._build_tender_supplier_summary(enrichment),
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
        return candidates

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
        if candidate.segment_source == "document_segment":
            signals.append("segment_priority")
        elif candidate.segment_source == "extracted_fact":
            signals.append("fact_priority")
        else:
            signals.append("page_fallback")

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

        if candidate.segment_source == "document_segment":
            signals.append("segment_priority")
        elif candidate.segment_source == "extracted_fact":
            signals.append("fact_priority")
        else:
            signals.append("page_fallback")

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
