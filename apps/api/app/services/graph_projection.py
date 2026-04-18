from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select

from app.services.identity import IdentifierNormalizationError, normalize_rut_uy
from procurement_db.models import (
    Document,
    Entity,
    EntityIdentifier,
    ExtractedFact,
    Organization,
    SupplierView,
    SupplierAwardHistory,
    Tender,
)


@dataclass(frozen=True)
class GraphProjectionResult:
    reset: bool
    constraints_applied: int
    org_nodes: int
    entity_nodes: int
    supplier_view_nodes: int
    tender_nodes: int
    item_nodes: int
    document_nodes: int
    rule_nodes: int
    published_edges: int
    has_procurement_view_edges: int
    awarded_edges: int
    has_item_edges: int
    has_document_edges: int
    yields_rule_edges: int


class GraphProjectionService:
    ITEM_FACT_TOKENS = ("item", "rubro", "cpv")
    RULE_FACT_TOKENS = ("rule", "plazo", "garantia", "criterio")

    def __init__(self, session_manager, neo4j_client) -> None:
        self._session_manager = session_manager
        self._neo4j_client = neo4j_client

    def reload_projection(self, *, reset: bool = False, limit_tenders: int | None = None) -> GraphProjectionResult:
        self._ensure_constraints()
        if reset:
            self._reset_projection()

        counters = {
            "constraints_applied": 7,
            "org_nodes": 0,
            "entity_nodes": 0,
            "supplier_view_nodes": 0,
            "tender_nodes": 0,
            "item_nodes": 0,
            "document_nodes": 0,
            "rule_nodes": 0,
            "published_edges": 0,
            "has_procurement_view_edges": 0,
            "awarded_edges": 0,
            "has_item_edges": 0,
            "has_document_edges": 0,
            "yields_rule_edges": 0,
        }

        with self._session_manager.session() as session:
            tender_stmt = select(Tender).order_by(Tender.published_at.desc().nullslast(), Tender.created_at.desc())
            if limit_tenders is not None:
                tender_stmt = tender_stmt.limit(limit_tenders)
            tenders = session.scalars(tender_stmt).all()
            tender_ids = [tender.id for tender in tenders]
            external_ids = [tender.external_id for tender in tenders if tender.external_id]

            organizations = {
                item.id: item
                for item in session.scalars(
                    select(Organization).where(Organization.id.in_([tender.buyer_id for tender in tenders if tender.buyer_id is not None]))
                ).all()
            }
            documents = session.scalars(select(Document).where(Document.tender_id.in_(tender_ids))).all() if tender_ids else []
            facts = session.scalars(
                select(ExtractedFact).join(Document, Document.id == ExtractedFact.document_id).where(Document.tender_id.in_(tender_ids))
            ).all() if tender_ids else []
            awards = session.scalars(
                select(SupplierAwardHistory).where(SupplierAwardHistory.ocid.in_(external_ids))
            ).all() if external_ids else []

            supplier_views = session.scalars(select(SupplierView)).all()
            entities = {
                item.id: item
                for item in session.scalars(select(Entity).where(Entity.id.in_([view.entity_id for view in supplier_views]))).all()
            } if supplier_views else {}
            active_identifiers = session.scalars(
                select(EntityIdentifier).where(
                    EntityIdentifier.scheme_code == "rut_uy",
                    EntityIdentifier.is_active.is_(True),
                )
            ).all()

        identifier_map: dict[str, SupplierView] = {}
        for identifier in active_identifiers:
            matching_view = next((view for view in supplier_views if view.entity_id == identifier.entity_id), None)
            if matching_view is None:
                continue
            identifier_map.setdefault(identifier.normalized_value, matching_view)

        for tender in tenders:
            self._neo4j_client.run_query(
                """
                MERGE (t:Tender {id: $id})
                SET t.external_id = $external_id,
                    t.title = $title,
                    t.status = $status,
                    t.procurement_method = $procurement_method
                """,
                {
                    "id": str(tender.id),
                    "external_id": tender.external_id,
                    "title": tender.title,
                    "status": tender.status,
                    "procurement_method": tender.procurement_method,
                },
            )
            counters["tender_nodes"] += 1
            if tender.buyer_id and tender.buyer_id in organizations:
                org = organizations[tender.buyer_id]
                self._neo4j_client.run_query(
                    """
                    MERGE (o:Org {id: $id})
                    SET o.name = $name, o.country_code = $country_code
                    MERGE (o)-[:PUBLISHED]->(t:Tender {id: $tender_id})
                    """,
                    {
                        "id": str(org.id),
                        "name": org.name,
                        "country_code": org.country_code,
                        "tender_id": str(tender.id),
                    },
                )
                counters["org_nodes"] += 1
                counters["published_edges"] += 1

        for view in supplier_views:
            entity = entities.get(view.entity_id)
            if entity is None:
                continue
            self._neo4j_client.run_query(
                """
                MERGE (e:Entity {id: $entity_id})
                SET e.entity_type = $entity_type,
                    e.canonical_name = $canonical_name,
                    e.normalized_name = $normalized_name,
                    e.lifecycle_status = $lifecycle_status
                MERGE (sv:SupplierView {id: $supplier_view_id})
                SET sv.entity_id = $entity_id,
                    sv.supplier_id = $supplier_id,
                    sv.tax_id = $tax_id,
                    sv.canonical_name = $view_name,
                    sv.normalized_name = $view_normalized_name,
                    sv.coverage_status = $coverage_status
                MERGE (e)-[:HAS_PROCUREMENT_VIEW]->(sv)
                """,
                {
                    "entity_id": str(entity.id),
                    "entity_type": entity.entity_type,
                    "canonical_name": entity.canonical_name,
                    "normalized_name": entity.normalized_name,
                    "lifecycle_status": entity.lifecycle_status,
                    "supplier_view_id": str(view.id),
                    "supplier_id": str(view.supplier_id) if view.supplier_id else None,
                    "tax_id": view.supplier_tax_id,
                    "view_name": view.canonical_name,
                    "view_normalized_name": view.normalized_name,
                    "coverage_status": view.coverage_status,
                },
            )
            counters["entity_nodes"] += 1
            counters["supplier_view_nodes"] += 1
            counters["has_procurement_view_edges"] += 1

        for document in documents:
            self._neo4j_client.run_query(
                """
                MERGE (d:Document {id: $id})
                SET d.title = $title,
                    d.file_name = $file_name,
                    d.document_type = $document_type,
                    d.source_url = $source_url
                MERGE (t:Tender {id: $tender_id})
                MERGE (t)-[:HAS_DOCUMENT]->(d)
                """,
                {
                    "id": str(document.id),
                    "title": document.title or document.file_name,
                    "file_name": document.file_name,
                    "document_type": document.document_type,
                    "source_url": document.source_url,
                    "tender_id": str(document.tender_id),
                },
            )
            counters["document_nodes"] += 1
            counters["has_document_edges"] += 1

        item_counter = 0
        rule_counter = 0
        for fact in facts:
            fact_name = (fact.fact_name or "").lower()
            fact_value = fact.fact_value_text or fact.fact_value
            if not fact_value:
                continue
            if any(token in fact_name for token in self.ITEM_FACT_TOKENS):
                item_counter += 1
                self._neo4j_client.run_query(
                    """
                    MERGE (i:Item {id: $id})
                    SET i.label = $label, i.fact_name = $fact_name
                    MERGE (t:Tender {id: $tender_id})
                    MERGE (t)-[:HAS_ITEM]->(i)
                    """,
                    {
                        "id": f"{fact.document_id}:{item_counter}",
                        "label": fact_value,
                        "fact_name": fact.fact_name,
                        "tender_id": str(self._document_tender_id(documents, fact.document_id)),
                    },
                )
                counters["item_nodes"] += 1
                counters["has_item_edges"] += 1
                continue
            if any(token in fact_name for token in self.RULE_FACT_TOKENS):
                rule_counter += 1
                self._neo4j_client.run_query(
                    """
                    MERGE (r:Rule {id: $id})
                    SET r.label = $label, r.fact_name = $fact_name
                    MERGE (d:Document {id: $document_id})
                    MERGE (d)-[:YIELDS_RULE]->(r)
                    """,
                    {
                        "id": str(fact.id),
                        "label": fact_value,
                        "fact_name": fact.fact_name,
                        "document_id": str(fact.document_id),
                    },
                )
                counters["rule_nodes"] += 1
                counters["yields_rule_edges"] += 1

        for award in awards:
            try:
                normalized = normalize_rut_uy(award.supplier_tax_id)
            except IdentifierNormalizationError:
                continue
            supplier_view = identifier_map.get(normalized)
            tender = next((item for item in tenders if item.external_id == award.ocid), None)
            if supplier_view is None or tender is None:
                continue
            self._neo4j_client.run_query(
                """
                MERGE (sv:SupplierView {id: $supplier_view_id})
                MERGE (t:Tender {id: $tender_id})
                MERGE (sv)-[:AWARDED]->(t)
                """,
                {
                    "supplier_view_id": str(supplier_view.id),
                    "tender_id": str(tender.id),
                },
            )
            counters["awarded_edges"] += 1

        return GraphProjectionResult(reset=reset, **counters)

    def _ensure_constraints(self) -> None:
        statements = [
            "CREATE CONSTRAINT org_id IF NOT EXISTS FOR (n:Org) REQUIRE n.id IS UNIQUE",
            "CREATE CONSTRAINT entity_id IF NOT EXISTS FOR (n:Entity) REQUIRE n.id IS UNIQUE",
            "CREATE CONSTRAINT supplier_view_id IF NOT EXISTS FOR (n:SupplierView) REQUIRE n.id IS UNIQUE",
            "CREATE CONSTRAINT tender_id IF NOT EXISTS FOR (n:Tender) REQUIRE n.id IS UNIQUE",
            "CREATE CONSTRAINT item_id IF NOT EXISTS FOR (n:Item) REQUIRE n.id IS UNIQUE",
            "CREATE CONSTRAINT document_id IF NOT EXISTS FOR (n:Document) REQUIRE n.id IS UNIQUE",
            "CREATE CONSTRAINT rule_id IF NOT EXISTS FOR (n:Rule) REQUIRE n.id IS UNIQUE",
        ]
        for statement in statements:
            self._neo4j_client.run_query(statement)

    def _reset_projection(self) -> None:
        self._neo4j_client.run_query(
            """
            MATCH (n)
            WHERE n:Org OR n:Entity OR n:SupplierView OR n:Tender OR n:Item OR n:Document OR n:Rule
            DETACH DELETE n
            """
        )

    @staticmethod
    def _document_tender_id(documents: list[Document], document_id) -> str:
        document = next(item for item in documents if item.id == document_id)
        return str(document.tender_id)
