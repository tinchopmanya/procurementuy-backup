from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import String, cast, select

from app.services.identity import EntityResolutionService, IdentifierNormalizationError, normalize_rut_uy
from app.schemas.graph import GraphEdge, GraphNode, GraphResponseMeta, ProcurementGraphResponse
from procurement_db.models import (
    Document,
    DocumentSegment,
    Entity,
    EntityIdentifier,
    ExtractedFact,
    Organization,
    SupplierAwardHistory,
    SupplierView,
    Tender,
    TenderScore,
)


class GraphQueryService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager
        self._entity_resolution_service = EntityResolutionService(session_manager)

    @staticmethod
    def _parse_uuid(value: str) -> uuid.UUID | None:
        try:
            return uuid.UUID(str(value))
        except (TypeError, ValueError, AttributeError):
            return None

    def _resolve_focus_context(self, session, focus_node_id: str | None) -> dict[str, Any]:
        if not focus_node_id or ":" not in focus_node_id:
            return {}

        prefix, raw_value = focus_node_id.split(":", 1)
        node_type = prefix.lower()

        if node_type == "tender":
            parsed_uuid = self._parse_uuid(raw_value)
            if parsed_uuid:
                tender = session.scalar(select(Tender).where(Tender.id == parsed_uuid))
                if tender:
                    return {"node_type": node_type, "tender_ids": [tender.id], "focus_node_id": focus_node_id}
            tender = session.scalar(select(Tender).where((Tender.external_id == raw_value) | (Tender.source_record_id == raw_value)))
            if tender:
                return {"node_type": node_type, "tender_ids": [tender.id], "focus_node_id": f"tender:{tender.id}"}

        if node_type == "org":
            parsed_uuid = self._parse_uuid(raw_value)
            if parsed_uuid:
                return {"node_type": node_type, "org_id": str(parsed_uuid), "focus_node_id": focus_node_id}

        if node_type == "supplier":
            parsed_uuid = self._parse_uuid(raw_value)
            if parsed_uuid:
                return {
                    "node_type": node_type,
                    "entity_id": str(parsed_uuid),
                    "supplier_view_id": str(parsed_uuid),
                    "focus_node_id": focus_node_id,
                }
            return {"node_type": node_type, "supplier_rut": raw_value, "focus_node_id": focus_node_id}

        if node_type == "entity":
            parsed_uuid = self._parse_uuid(raw_value)
            if parsed_uuid:
                return {"node_type": node_type, "entity_id": str(parsed_uuid), "focus_node_id": focus_node_id}

        if node_type == "supplierview":
            parsed_uuid = self._parse_uuid(raw_value)
            if parsed_uuid:
                return {"node_type": node_type, "supplier_view_id": str(parsed_uuid), "focus_node_id": focus_node_id}

        if node_type == "document":
            parsed_uuid = self._parse_uuid(raw_value)
            if parsed_uuid:
                document = session.scalar(select(Document).where(Document.id == parsed_uuid))
                if document:
                    return {
                        "node_type": node_type,
                        "tender_ids": [document.tender_id],
                        "document_ids": [document.id],
                        "focus_node_id": focus_node_id,
                    }

        if node_type == "fact":
            parsed_uuid = self._parse_uuid(raw_value)
            if parsed_uuid:
                fact = session.scalar(select(ExtractedFact).where(ExtractedFact.id == parsed_uuid))
                if fact:
                    document = session.scalar(select(Document).where(Document.id == fact.document_id))
                    if document:
                        return {
                            "node_type": node_type,
                            "tender_ids": [document.tender_id],
                            "document_ids": [document.id],
                            "fact_ids": [fact.id],
                            "focus_node_id": focus_node_id,
                        }

        if node_type == "award":
            parsed_uuid = self._parse_uuid(raw_value)
            if parsed_uuid:
                award = session.scalar(select(SupplierAwardHistory).where(SupplierAwardHistory.id == parsed_uuid))
                if award:
                    tender = session.scalar(select(Tender).where(Tender.external_id == award.ocid))
                    if tender:
                        return {
                            "node_type": node_type,
                            "tender_ids": [tender.id],
                            "supplier_rut": award.supplier_tax_id,
                            "award_ids": [award.id],
                            "focus_node_id": focus_node_id,
                        }

        if node_type == "evidence" and raw_value.startswith("award-doc:"):
            parsed_uuid = self._parse_uuid(raw_value.split("award-doc:", 1)[1])
            if parsed_uuid:
                award = session.scalar(select(SupplierAwardHistory).where(SupplierAwardHistory.id == parsed_uuid))
                if award:
                    tender = session.scalar(select(Tender).where(Tender.external_id == award.ocid))
                    if tender:
                        return {
                            "node_type": node_type,
                            "tender_ids": [tender.id],
                            "supplier_rut": award.supplier_tax_id,
                            "award_ids": [award.id],
                            "focus_node_id": focus_node_id,
                        }

        return {}

    @staticmethod
    def _segment_preview(segment: DocumentSegment | None) -> str | None:
        if not segment or not segment.text_content:
            return None
        text = " ".join(segment.text_content.split())
        return text[:220] if len(text) <= 220 else f"{text[:217]}..."

    @staticmethod
    def _match_segment_for_fact(segments: list[DocumentSegment], fact: ExtractedFact) -> DocumentSegment | None:
        overlapping = [
            segment
            for segment in segments
            if segment.page_from <= fact.page_to and segment.page_to >= fact.page_from
        ]
        if not overlapping:
            return None

        fact_name = (fact.fact_name or "").lower()
        for segment in overlapping:
            blob = f"{segment.section_label or ''} {segment.text_content or ''}".lower()
            if fact_name and fact_name.replace("_", " ")[:18] in blob:
                return segment
        return overlapping[0]

    def get_procurement_graph(
        self,
        *,
        ocid: str | None = None,
        tender_id: str | None = None,
        supplier_rut: str | None = None,
        org_id: str | None = None,
        focus_node_id: str | None = None,
        limit: int = 30,
        depth: int = 1,
        radius: int = 1,
    ) -> ProcurementGraphResponse:
        limit = max(1, min(limit, 100))
        depth = max(1, min(depth, 2))
        radius = max(1, min(radius, 2))

        filters: dict[str, Any] = {
            "ocid": ocid,
            "tender_id": tender_id,
            "supplier_rut": supplier_rut,
            "org_id": org_id,
            "focus_node_id": focus_node_id,
            "limit": limit,
            "depth": depth,
            "radius": radius,
        }

        with self._session_manager.session() as session:
            focus_context = self._resolve_focus_context(session, focus_node_id)
            supplier_rut = focus_context.get("supplier_rut") or supplier_rut
            org_id = focus_context.get("org_id") or org_id
            resolved_entity_id = focus_context.get("entity_id")
            resolved_supplier_view_id = focus_context.get("supplier_view_id")
            supplier_identity = self._resolve_supplier_identity(
                session,
                supplier_rut=supplier_rut,
                entity_id=resolved_entity_id,
                supplier_view_id=resolved_supplier_view_id,
            )

            if focus_context.get("node_type") in {"document", "fact", "award", "evidence"}:
                depth = 2
            else:
                depth = max(depth, radius)
            filters["supplier_rut"] = supplier_rut
            filters["org_id"] = org_id
            filters["depth"] = depth
            if supplier_identity is not None:
                filters["entity_id"] = supplier_identity["entity_id"]
                filters["supplier_view_id"] = supplier_identity["supplier_view_id"]

            tender_query = select(Tender).order_by(Tender.published_at.desc().nullslast(), Tender.created_at.desc())
            focus_tender_ids = focus_context.get("tender_ids") or []
            if focus_tender_ids:
                tender_query = tender_query.where(Tender.id.in_(focus_tender_ids))
            if tender_id:
                tender_query = tender_query.where((Tender.external_id == tender_id) | (cast(Tender.id, String) == tender_id))
            if ocid:
                tender_query = tender_query.where((Tender.external_id == ocid) | (Tender.source_record_id == ocid))
            if org_id:
                tender_query = tender_query.where(cast(Tender.buyer_id, String) == org_id)

            tenders = session.scalars(tender_query.limit(limit)).all()
            tender_ids = [item.id for item in tenders]

            if supplier_identity is not None and tender_ids:
                award_rows = session.scalars(
                    select(SupplierAwardHistory).where(
                        SupplierAwardHistory.supplier_tax_id.in_(supplier_identity["normalized_values"]),
                        SupplierAwardHistory.ocid.in_([item.external_id for item in tenders]),
                    )
                ).all()
                allowed_ocids = {row.ocid for row in award_rows}
                tenders = [item for item in tenders if item.external_id in allowed_ocids]
                tender_ids = [item.id for item in tenders]
            elif supplier_rut:
                tenders = []
                tender_ids = []

            score_by_tender = {
                row.tender_id: row
                for row in session.scalars(select(TenderScore).where(TenderScore.tender_id.in_(tender_ids))).all()
            } if tender_ids else {}

            documents = session.scalars(
                select(Document)
                .where(Document.tender_id.in_(tender_ids))
                .order_by(Document.downloaded_at.desc().nullslast(), Document.created_at.desc())
                .limit(limit * 4)
            ).all() if tender_ids else []
            documents_by_tender: dict[Any, list[Document]] = {}
            for doc in documents:
                documents_by_tender.setdefault(doc.tender_id, []).append(doc)
            document_ids = [document.id for document in documents]

            segments = session.scalars(
                select(DocumentSegment)
                .where(DocumentSegment.document_id.in_(document_ids))
                .order_by(DocumentSegment.page_from.asc(), DocumentSegment.segment_order.asc())
                .limit(limit * 16)
            ).all() if document_ids else []
            segments_by_document: dict[Any, list[DocumentSegment]] = {}
            for segment in segments:
                segments_by_document.setdefault(segment.document_id, []).append(segment)

            facts = session.scalars(
                select(ExtractedFact)
                .join(Document, Document.id == ExtractedFact.document_id)
                .where(Document.tender_id.in_(tender_ids))
                .order_by(ExtractedFact.created_at.desc())
                .limit(limit * 8)
            ).all() if tender_ids else []
            facts_by_document: dict[Any, list[ExtractedFact]] = {}
            for fact in facts:
                facts_by_document.setdefault(fact.document_id, []).append(fact)

            org_ids = [item.buyer_id for item in tenders if item.buyer_id is not None]
            organizations = {
                item.id: item
                for item in session.scalars(select(Organization).where(Organization.id.in_(org_ids))).all()
            } if org_ids else {}

            award_rows = session.scalars(
                select(SupplierAwardHistory)
                .where(SupplierAwardHistory.ocid.in_([item.external_id for item in tenders]))
                .order_by(SupplierAwardHistory.award_date.desc().nullslast(), SupplierAwardHistory.created_at.desc())
                .limit(limit * 3)
            ).all() if tenders else []
            supplier_binding_map = self._load_supplier_binding_map(session, award_rows)

        nodes: dict[str, GraphNode] = {}
        edges: dict[str, GraphEdge] = {}

        def ensure_node(node: GraphNode) -> None:
            if node.id not in nodes:
                nodes[node.id] = node

        def ensure_edge(edge: GraphEdge) -> None:
            if edge.id not in edges and edge.source in nodes and edge.target in nodes:
                edges[edge.id] = edge

        for tender in tenders:
            tender_key = f"tender:{tender.id}"
            score = score_by_tender.get(tender.id)
            tender_score = score.opportunity_score if score else None
            ensure_node(
                GraphNode(
                    id=tender_key,
                    type="Tender",
                    label=tender.title,
                    status=tender.status,
                    score=tender_score,
                    source_ref=tender.external_id,
                    meta={
                        "published_at": tender.published_at.isoformat() if tender.published_at else None,
                        "closing_at": tender.closing_at.isoformat() if tender.closing_at else None,
                        "procurement_method": tender.procurement_method,
                    },
                )
            )

            if tender.buyer_id and tender.buyer_id in organizations:
                org = organizations[tender.buyer_id]
                org_key = f"org:{org.id}"
                ensure_node(
                    GraphNode(
                        id=org_key,
                        type="Org",
                        label=org.name,
                        status="active",
                        source_ref=str(org.id),
                        meta={"country_code": org.country_code},
                    )
                )
                ensure_edge(
                    GraphEdge(
                        id=f"published:{org.id}:{tender.id}",
                        source=org_key,
                        target=tender_key,
                        type="PUBLISHED",
                        label="publica",
                        weight=1,
                    )
                )

            for document in documents_by_tender.get(tender.id, []):
                doc_key = f"document:{document.id}"
                ensure_node(
                    GraphNode(
                        id=doc_key,
                        type="Document",
                        label=document.title or document.file_name,
                        status=document.text_extraction_status,
                        source_ref=document.source_url,
                        meta={
                            "document_type": document.document_type,
                            "mime_type": document.mime_type,
                            "document_title": document.title or document.file_name,
                            "document_id": str(document.id),
                            "segment_count": len(segments_by_document.get(document.id, [])),
                            "section_label": next((segment.section_label for segment in segments_by_document.get(document.id, []) if segment.section_label), None),
                            "page_from": segments_by_document.get(document.id, [None])[0].page_from if segments_by_document.get(document.id) else None,
                            "page_to": segments_by_document.get(document.id, [None])[0].page_to if segments_by_document.get(document.id) else None,
                            "snippet": self._segment_preview(segments_by_document.get(document.id, [None])[0] if segments_by_document.get(document.id) else None),
                        },
                    )
                )
                ensure_edge(
                    GraphEdge(
                        id=f"has_document:{tender.id}:{document.id}",
                        source=tender_key,
                        target=doc_key,
                        type="HAS_DOCUMENT",
                        label="has document",
                        weight=1,
                    )
                )

                if depth < 2:
                    continue

                item_counter = 0
                for fact in facts_by_document.get(document.id, [])[:8]:
                    matched_segment = self._match_segment_for_fact(segments_by_document.get(document.id, []), fact)
                    fact_name = (fact.fact_name or "").lower()
                    if any(token in fact_name for token in ("item", "rubro", "cpv")):
                        item_counter += 1
                        item_id = f"item:{document.id}:{item_counter}"
                        ensure_node(
                            GraphNode(
                                id=item_id,
                                type="Item",
                                label=fact.fact_value_text or fact.fact_value,
                                status="extracted",
                                score=fact.confidence * 100,
                                source_ref=str(document.id),
                                meta={
                                    "fact_name": fact.fact_name,
                                    "document_title": document.title or document.file_name,
                                    "document_id": str(document.id),
                                    "page_from": fact.page_from,
                                    "page_to": fact.page_to,
                                    "confidence": fact.confidence,
                                    "source_snippet": fact.source_snippet,
                                    "section_label": matched_segment.section_label if matched_segment else None,
                                },
                            )
                        )
                        ensure_edge(
                            GraphEdge(
                                id=f"has_item:{document.id}:{item_counter}",
                                source=tender_key,
                                target=item_id,
                                type="HAS_ITEM",
                                label="has item",
                                weight=1,
                            )
                        )
                        continue

                    if any(token in fact_name for token in ("rule", "plazo", "garantia", "criterio")):
                        node_type = "Rule"
                        edge_type = "YIELDS_RULE"
                        edge_label = "yields rule"
                    else:
                        node_type = "Evidence"
                        edge_type = "EVIDENCE_FROM"
                        edge_label = "evidence"

                    fact_key = f"fact:{fact.id}"
                    ensure_node(
                        GraphNode(
                            id=fact_key,
                            type=node_type,
                            label=fact.fact_value_text or fact.fact_value,
                            status="extracted",
                            score=fact.confidence * 100,
                            source_ref=f"document:{document.id}",
                            meta={
                                "fact_name": fact.fact_name,
                                "page_from": fact.page_from,
                                "page_to": fact.page_to,
                                "confidence": fact.confidence,
                                "source_snippet": fact.source_snippet,
                                "document_title": document.title or document.file_name,
                                "document_id": str(document.id),
                                "section_label": matched_segment.section_label if matched_segment else None,
                                "segment_type": matched_segment.segment_type if matched_segment else None,
                            },
                        )
                    )
                    ensure_edge(
                        GraphEdge(
                            id=f"{edge_type.lower()}:{document.id}:{fact.id}",
                            source=doc_key,
                            target=fact_key,
                            type=edge_type,
                            label=edge_label,
                            weight=1,
                        )
                    )

        for award in award_rows:
            tender_match = next((item for item in tenders if item.external_id == award.ocid), None)
            if not tender_match:
                continue
            tender_key = f"tender:{tender_match.id}"
            binding = supplier_binding_map.get(self._normalize_award_tax_id(award.supplier_tax_id))
            supplier_ref = binding["supplier_view_id"] if binding is not None else award.supplier_tax_id
            supplier_key = f"supplier:{supplier_ref}"
            award_key = f"award:{award.id}"

            ensure_node(
                GraphNode(
                    id=supplier_key,
                    type="Supplier",
                    label=award.supplier_name or award.supplier_tax_id,
                    status="linked",
                    source_ref=award.supplier_tax_id,
                    meta={
                        "tax_id": award.supplier_tax_id,
                        "entity_id": binding["entity_id"] if binding else None,
                        "supplier_view_id": binding["supplier_view_id"] if binding else None,
                        "canonical_name": binding["canonical_name"] if binding else None,
                    },
                )
            )
            ensure_node(
                    GraphNode(
                        id=award_key,
                        type="Award",
                        label=award.award_title or f"Award {award.award_id}",
                        status=award.award_status or "recorded",
                        source_ref=award.ocid,
                        meta={
                            "amount": award.amount,
                            "amount_currency": award.amount_currency,
                            "award_date": award.award_date.isoformat() if award.award_date else None,
                            "award_id": award.award_id,
                            "supplier_tax_id": award.supplier_tax_id,
                            "award_document_url": award.award_document_url,
                        },
                    )
                )
            ensure_edge(
                GraphEdge(
                    id=f"bid_by:{tender_match.id}:{award.supplier_tax_id}",
                    source=tender_key,
                    target=supplier_key,
                    type="BID_BY",
                    label="bid by",
                    weight=1,
                )
            )
            ensure_edge(
                GraphEdge(
                    id=f"awarded_to:{award.id}:{award.supplier_tax_id}",
                    source=award_key,
                    target=supplier_key,
                    type="AWARDED_TO",
                    label="awarded to",
                    weight=2,
                )
            )
            if award.award_document_url:
                evidence_key = f"evidence:award-doc:{award.id}"
                ensure_node(
                    GraphNode(
                        id=evidence_key,
                        type="Evidence",
                        label="Award document",
                        status="linked",
                        source_ref=award.award_document_url,
                        meta={
                            "document_title": award.award_title or "Award document",
                            "document_id": str(award.id),
                            "source_url": award.award_document_url,
                            "confidence": None,
                        },
                    )
                )
                ensure_edge(
                    GraphEdge(
                        id=f"evidence_from:{award.id}",
                        source=award_key,
                        target=evidence_key,
                        type="EVIDENCE_FROM",
                        label="evidence from",
                        weight=1,
                    )
                )

        return ProcurementGraphResponse(
            nodes=list(nodes.values()),
            edges=list(edges.values()),
            meta=GraphResponseMeta(
                generated_at=datetime.now(tz=timezone.utc),
                source="postgres",
                filters=filters,
            ),
        )

    def _resolve_supplier_identity(
        self,
        session,
        *,
        supplier_rut: str | None,
        entity_id: str | None,
        supplier_view_id: str | None,
    ) -> dict[str, Any] | None:
        if supplier_view_id or entity_id:
            parsed_supplier_view_id = self._parse_uuid(supplier_view_id) if supplier_view_id else None
            parsed_entity_id = self._parse_uuid(entity_id) if entity_id else None
            view = session.scalar(
                select(SupplierView).where(
                    SupplierView.id == (parsed_supplier_view_id or parsed_entity_id),
                )
            )
            if view is None and parsed_entity_id:
                view = session.scalar(select(SupplierView).where(SupplierView.entity_id == parsed_entity_id))
            if view is None:
                return None
            normalized_values = [
                item.normalized_value
                for item in session.scalars(
                    select(EntityIdentifier).where(
                        EntityIdentifier.entity_id == view.entity_id,
                        EntityIdentifier.scheme_code == "rut_uy",
                        EntityIdentifier.is_active.is_(True),
                    )
                ).all()
            ]
            return {
                "entity_id": str(view.entity_id),
                "supplier_view_id": str(view.id),
                "normalized_values": normalized_values or ([view.supplier_tax_id] if view.supplier_tax_id else []),
            }
        if not supplier_rut:
            return None
        try:
            resolution = self._entity_resolution_service.resolve_exact("rut_uy", supplier_rut)
        except IdentifierNormalizationError:
            return None
        if resolution.status != "exact" or resolution.entity_id is None:
            return None
        parsed_entity_id = self._parse_uuid(resolution.entity_id)
        if parsed_entity_id is None:
            return None
        view = session.scalar(select(SupplierView).where(SupplierView.entity_id == parsed_entity_id))
        if view is None:
            return None
        normalized_values = [
            item.normalized_value
            for item in session.scalars(
                select(EntityIdentifier).where(
                    EntityIdentifier.entity_id == view.entity_id,
                    EntityIdentifier.scheme_code == "rut_uy",
                    EntityIdentifier.is_active.is_(True),
                )
            ).all()
        ]
        return {
            "entity_id": resolution.entity_id,
            "supplier_view_id": str(view.id),
            "normalized_values": normalized_values or ([view.supplier_tax_id] if view.supplier_tax_id else []),
        }

    def _load_supplier_binding_map(self, session, award_rows: list[SupplierAwardHistory]) -> dict[str, dict[str, Any]]:
        normalized_award_tax_ids = {
            normalized
            for normalized in (self._normalize_award_tax_id(row.supplier_tax_id) for row in award_rows)
            if normalized is not None
        }
        if not normalized_award_tax_ids:
            return {}
        identifier_rows = session.execute(
            select(EntityIdentifier, Entity, SupplierView)
            .join(Entity, Entity.id == EntityIdentifier.entity_id)
            .join(SupplierView, SupplierView.entity_id == Entity.id)
            .where(
                EntityIdentifier.scheme_code == "rut_uy",
                EntityIdentifier.is_active.is_(True),
                EntityIdentifier.normalized_value.in_(normalized_award_tax_ids),
            )
            .order_by(EntityIdentifier.is_primary.desc(), SupplierView.created_at.asc())
        ).all()
        grouped: dict[str, list[tuple[EntityIdentifier, Entity, SupplierView]]] = {}
        for identifier, entity, supplier_view in identifier_rows:
            grouped.setdefault(identifier.normalized_value, []).append((identifier, entity, supplier_view))

        binding_map: dict[str, dict[str, Any]] = {}
        for normalized_value, rows in grouped.items():
            if len(rows) != 1:
                continue
            identifier, entity, supplier_view = rows[0]
            binding_map[normalized_value] = {
                "entity_id": str(entity.id),
                "supplier_view_id": str(supplier_view.id),
                "canonical_name": supplier_view.canonical_name or entity.canonical_name,
                "normalized_name": supplier_view.normalized_name or entity.normalized_name,
                "tax_id": identifier.normalized_value,
            }
        return binding_map

    @staticmethod
    def _normalize_award_tax_id(raw_value: str | None) -> str | None:
        try:
            return normalize_rut_uy(raw_value)
        except IdentifierNormalizationError:
            return None
