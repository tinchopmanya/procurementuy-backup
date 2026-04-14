from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import String, cast, select

from app.schemas.graph import GraphEdge, GraphNode, GraphResponseMeta, ProcurementGraphResponse
from procurement_db.models import Document, ExtractedFact, Organization, SupplierAwardHistory, Tender, TenderScore


class GraphQueryService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager

    def get_procurement_graph(
        self,
        *,
        ocid: str | None = None,
        tender_id: str | None = None,
        supplier_rut: str | None = None,
        org_id: str | None = None,
        limit: int = 30,
        depth: int = 1,
    ) -> ProcurementGraphResponse:
        limit = max(1, min(limit, 100))
        depth = max(1, min(depth, 2))

        filters: dict[str, Any] = {
            "ocid": ocid,
            "tender_id": tender_id,
            "supplier_rut": supplier_rut,
            "org_id": org_id,
            "limit": limit,
            "depth": depth,
        }

        with self._session_manager.session() as session:
            tender_query = select(Tender).order_by(Tender.published_at.desc().nullslast(), Tender.created_at.desc())
            if tender_id:
                tender_query = tender_query.where((Tender.external_id == tender_id) | (cast(Tender.id, String) == tender_id))
            if ocid:
                tender_query = tender_query.where((Tender.external_id == ocid) | (Tender.source_record_id == ocid))
            if org_id:
                tender_query = tender_query.where(cast(Tender.buyer_id, String) == org_id)

            tenders = session.scalars(tender_query.limit(limit)).all()
            tender_ids = [item.id for item in tenders]

            if supplier_rut and tender_ids:
                award_rows = session.scalars(
                    select(SupplierAwardHistory).where(
                        SupplierAwardHistory.supplier_tax_id == supplier_rut,
                        SupplierAwardHistory.ocid.in_([item.external_id for item in tenders]),
                    )
                ).all()
                allowed_ocids = {row.ocid for row in award_rows}
                tenders = [item for item in tenders if item.external_id in allowed_ocids]
                tender_ids = [item.id for item in tenders]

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
                        meta={"document_type": document.document_type, "mime_type": document.mime_type},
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
                                meta={"fact_name": fact.fact_name},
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
                            meta={"fact_name": fact.fact_name, "page_from": fact.page_from, "page_to": fact.page_to},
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
            supplier_key = f"supplier:{award.supplier_tax_id}"
            award_key = f"award:{award.id}"

            ensure_node(
                GraphNode(
                    id=supplier_key,
                    type="Supplier",
                    label=award.supplier_name or award.supplier_tax_id,
                    status="linked",
                    source_ref=award.supplier_tax_id,
                    meta={"tax_id": award.supplier_tax_id},
                )
            )
            ensure_node(
                GraphNode(
                    id=award_key,
                    type="Award",
                    label=award.award_title or f"Award {award.award_id}",
                    status=award.award_status or "recorded",
                    source_ref=award.ocid,
                    meta={"amount": award.amount, "amount_currency": award.amount_currency, "award_date": award.award_date.isoformat() if award.award_date else None},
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
                        meta={},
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
