from __future__ import annotations

from datetime import datetime, time
import uuid

from sqlalchemy import and_, func, or_, select

from app.schemas.product import (
    ProductCodeLabelOption,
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
from procurement_db.models import Document, DocumentPageText, ExtractedFact, Tender, TenderScore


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
                )
                for document in documents
            ],
            source_url=None,
            evidence_snapshot_id=str(tender.source_snapshot_id) if tender.source_snapshot_id else None,
            supplier_summary=self._build_tender_supplier_summary(enrichment),
        )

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
