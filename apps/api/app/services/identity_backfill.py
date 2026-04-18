from __future__ import annotations

import uuid
from collections import Counter
from dataclasses import dataclass

from sqlalchemy import select

from app.services.identity import IdentifierNormalizationError, normalize_rut_uy
from procurement_db.models import Entity, EntityIdentifier, EntityIdentifierConflict, EntityMatchReview, Supplier, SupplierView


BACKFILL_SOURCE = "suppliers_backfill_v31_block2"


@dataclass(frozen=True)
class IdentityBackfillResult:
    suppliers_seen: int
    entities_created: int
    entities_existing: int
    identifiers_created: int
    identifiers_existing: int
    ambiguous_identifiers_skipped: int
    supplier_views_created: int
    supplier_views_existing: int
    conflicts_created: int
    conflicts_existing: int
    invalid_identifiers_skipped: int
    errors: int
    applied: bool


class IdentityBackfillService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager

    def backfill_from_suppliers(
        self,
        *,
        apply: bool = True,
        limit: int | None = None,
        supplier_id: uuid.UUID | None = None,
    ) -> IdentityBackfillResult:
        counters = {
            "suppliers_seen": 0,
            "entities_created": 0,
            "entities_existing": 0,
            "identifiers_created": 0,
            "identifiers_existing": 0,
            "ambiguous_identifiers_skipped": 0,
            "supplier_views_created": 0,
            "supplier_views_existing": 0,
            "conflicts_created": 0,
            "conflicts_existing": 0,
            "invalid_identifiers_skipped": 0,
            "errors": 0,
            "applied": apply,
        }
        with self._session_manager.session() as session:
            ambiguous_identifier_counts = self._load_ambiguous_identifier_counts(session)
            stmt = select(Supplier).order_by(Supplier.created_at.asc(), Supplier.id.asc())
            if supplier_id is not None:
                stmt = stmt.where(Supplier.id == supplier_id)
            if limit is not None:
                stmt = stmt.limit(limit)
            suppliers = session.scalars(stmt).all()
            for supplier in suppliers:
                counters["suppliers_seen"] += 1
                entity, created = self._ensure_entity(session, supplier)
                if created:
                    counters["entities_created"] += 1
                else:
                    counters["entities_existing"] += 1
                supplier_view, view_created = self._ensure_supplier_view(session, supplier, entity)
                if view_created:
                    counters["supplier_views_created"] += 1
                else:
                    counters["supplier_views_existing"] += 1
                (
                    identifier_created,
                    identifier_existing,
                    ambiguous_identifier_skipped,
                    conflict_created,
                    conflict_existing,
                    invalid_identifier,
                ) = self._ensure_primary_rut_identifier(
                    session,
                    supplier=supplier,
                    entity=entity,
                    supplier_view=supplier_view,
                    ambiguous_identifier_counts=ambiguous_identifier_counts,
                )
                if identifier_created:
                    counters["identifiers_created"] += 1
                if identifier_existing:
                    counters["identifiers_existing"] += 1
                if ambiguous_identifier_skipped:
                    counters["ambiguous_identifiers_skipped"] += 1
                if conflict_created:
                    counters["conflicts_created"] += 1
                if conflict_existing:
                    counters["conflicts_existing"] += 1
                if invalid_identifier:
                    counters["invalid_identifiers_skipped"] += 1
            if apply:
                session.commit()
            else:
                session.rollback()
        return IdentityBackfillResult(**counters)

    def _ensure_entity(self, session, supplier: Supplier) -> tuple[Entity, bool]:
        entity = session.get(Entity, supplier.id)
        if entity is None:
            entity = Entity(
                id=supplier.id,
                entity_type="supplier",
                canonical_name=supplier.name,
                normalized_name=supplier.normalized_name,
                metadata_json=self._build_trace_metadata(supplier),
            )
            session.add(entity)
            session.flush()
            return entity, True
        updated = False
        if entity.entity_type != "supplier":
            entity.entity_type = "supplier"
            updated = True
        if entity.canonical_name is None and supplier.name is not None:
            entity.canonical_name = supplier.name
            updated = True
        if entity.normalized_name is None and supplier.normalized_name is not None:
            entity.normalized_name = supplier.normalized_name
            updated = True
        if updated:
            entity.metadata_json = self._merge_trace_metadata(entity.metadata_json, supplier)
            session.flush()
        return entity, False

    def _ensure_supplier_view(self, session, supplier: Supplier, entity: Entity) -> tuple[SupplierView, bool]:
        supplier_view = session.scalar(select(SupplierView).where(SupplierView.supplier_id == supplier.id))
        if supplier_view is None:
            supplier_view = SupplierView(
                id=supplier.id,
                entity_id=entity.id,
                supplier_id=supplier.id,
                supplier_tax_id=supplier.tax_id,
                canonical_name=supplier.name,
                normalized_name=supplier.normalized_name,
                rupe_status=supplier.rupe_status,
                dgi_cert_status=supplier.dgi_cert_status,
                coverage_status=self._derive_coverage_status(supplier),
                last_activity_at=supplier.last_activity_at,
                metadata_json=self._build_trace_metadata(supplier),
            )
            session.add(supplier_view)
            session.flush()
            return supplier_view, True
        updated = False
        if supplier_view.entity_id != entity.id:
            supplier_view.entity_id = entity.id
            updated = True
        if supplier_view.supplier_tax_id is None and supplier.tax_id is not None:
            supplier_view.supplier_tax_id = supplier.tax_id
            updated = True
        if supplier_view.canonical_name is None and supplier.name is not None:
            supplier_view.canonical_name = supplier.name
            updated = True
        if supplier_view.normalized_name is None and supplier.normalized_name is not None:
            supplier_view.normalized_name = supplier.normalized_name
            updated = True
        if supplier_view.rupe_status is None and supplier.rupe_status is not None:
            supplier_view.rupe_status = supplier.rupe_status
            updated = True
        if supplier_view.dgi_cert_status is None and supplier.dgi_cert_status is not None:
            supplier_view.dgi_cert_status = supplier.dgi_cert_status
            updated = True
        if supplier_view.last_activity_at is None and supplier.last_activity_at is not None:
            supplier_view.last_activity_at = supplier.last_activity_at
            updated = True
        desired_coverage = self._derive_coverage_status(supplier)
        if supplier_view.coverage_status == "partial" and desired_coverage == "strong":
            supplier_view.coverage_status = desired_coverage
            updated = True
        if updated:
            supplier_view.metadata_json = self._merge_trace_metadata(supplier_view.metadata_json, supplier)
            session.flush()
        return supplier_view, False

    def _ensure_primary_rut_identifier(
        self,
        session,
        *,
        supplier: Supplier,
        entity: Entity,
        supplier_view: SupplierView,
        ambiguous_identifier_counts: dict[str, int],
    ) -> tuple[bool, bool, bool, bool, bool, bool]:
        try:
            normalized_value = normalize_rut_uy(supplier.tax_id)
        except IdentifierNormalizationError:
            return False, False, False, False, False, True

        if ambiguous_identifier_counts.get(normalized_value, 0) > 1:
            self._ensure_match_review(
                session,
                normalized_value=normalized_value,
                candidate_count=ambiguous_identifier_counts[normalized_value],
                supplier=supplier,
            )
            if supplier_view.supplier_tax_id is None:
                supplier_view.supplier_tax_id = supplier.tax_id
                session.flush()
            return False, False, True, False, False, False

        existing_for_entity = session.scalar(
            select(EntityIdentifier).where(
                EntityIdentifier.entity_id == entity.id,
                EntityIdentifier.scheme_code == "rut_uy",
                EntityIdentifier.normalized_value == normalized_value,
            )
        )
        if existing_for_entity is not None:
            updated = False
            if not existing_for_entity.is_primary:
                existing_for_entity.is_primary = True
                updated = True
            if not existing_for_entity.is_active:
                existing_for_entity.is_active = True
                updated = True
            if updated:
                existing_for_entity.metadata_json = self._merge_trace_metadata(existing_for_entity.metadata_json, supplier)
                session.flush()
            return False, True, False, False, False, False

        conflicting_identifier = session.scalar(
            select(EntityIdentifier).where(
                EntityIdentifier.scheme_code == "rut_uy",
                EntityIdentifier.normalized_value == normalized_value,
                EntityIdentifier.is_active.is_(True),
                EntityIdentifier.entity_id != entity.id,
            )
        )
        if conflicting_identifier is not None:
            conflict_created, conflict_existing = self._ensure_conflict(
                session,
                normalized_value=normalized_value,
                left_entity_id=conflicting_identifier.entity_id,
                right_entity_id=entity.id,
                supplier=supplier,
            )
            if supplier_view.supplier_tax_id is None:
                supplier_view.supplier_tax_id = supplier.tax_id
                session.flush()
            return False, False, False, conflict_created, conflict_existing, False

        identifier = EntityIdentifier(
            id=self._deterministic_uuid("entity_identifier", str(entity.id), "rut_uy", normalized_value),
            entity_id=entity.id,
            scheme_code="rut_uy",
            raw_value=supplier.tax_id,
            normalized_value=normalized_value,
            country_code="UY",
            source_system="suppliers",
            confidence_score=1.0,
            is_primary=True,
            is_active=True,
            review_status="confirmed",
            metadata_json=self._build_trace_metadata(supplier),
        )
        session.add(identifier)
        session.flush()
        return True, False, False, False, False, False

    def _load_ambiguous_identifier_counts(self, session) -> dict[str, int]:
        normalized_counts: Counter[str] = Counter()
        rows = session.execute(select(Supplier.id, Supplier.tax_id)).all()
        for _, tax_id in rows:
            try:
                normalized_value = normalize_rut_uy(tax_id)
            except IdentifierNormalizationError:
                continue
            normalized_counts[normalized_value] += 1
        return {normalized_value: count for normalized_value, count in normalized_counts.items() if count > 1}

    def _ensure_conflict(self, session, *, normalized_value: str, left_entity_id, right_entity_id, supplier: Supplier) -> tuple[bool, bool]:
        ordered_ids = sorted([str(left_entity_id), str(right_entity_id)])
        left_id = uuid.UUID(ordered_ids[0])
        right_id = uuid.UUID(ordered_ids[1])
        existing = session.scalar(
            select(EntityIdentifierConflict).where(
                EntityIdentifierConflict.scheme_code == "rut_uy",
                EntityIdentifierConflict.normalized_value == normalized_value,
                EntityIdentifierConflict.left_entity_id == left_id,
                EntityIdentifierConflict.right_entity_id == right_id,
                EntityIdentifierConflict.conflict_type == "duplicate_identifier",
            )
        )
        if existing is not None:
            return False, True
        session.add(
            EntityIdentifierConflict(
                id=self._deterministic_uuid("entity_identifier_conflict", normalized_value, ordered_ids[0], ordered_ids[1]),
                scheme_code="rut_uy",
                normalized_value=normalized_value,
                left_entity_id=left_id,
                right_entity_id=right_id,
                conflict_type="duplicate_identifier",
                status="open",
                notes=f"Backfill detected duplicate supplier.tax_id for supplier {supplier.id}.",
            )
        )
        session.flush()
        return True, False

    def _ensure_match_review(self, session, *, normalized_value: str, candidate_count: int, supplier: Supplier) -> None:
        review_key = f"rut_uy:{normalized_value}:supplier_backfill"
        existing = session.scalar(select(EntityMatchReview).where(EntityMatchReview.review_key == review_key))
        if existing is not None:
            updated = False
            if existing.candidate_count != candidate_count:
                existing.candidate_count = candidate_count
                updated = True
            if existing.status != "open":
                existing.status = "open"
                updated = True
            if updated:
                session.flush()
            return
        session.add(
            EntityMatchReview(
                id=self._deterministic_uuid("entity_match_review", normalized_value),
                review_key=review_key,
                scheme_code="rut_uy",
                normalized_value=normalized_value,
                candidate_count=candidate_count,
                status="open",
                decision=None,
                notes=f"Backfill skipped ambiguous normalized rut_uy derived from supplier {supplier.id}.",
            )
        )
        session.flush()

    def _build_trace_metadata(self, supplier: Supplier) -> dict:
        return {
            "backfill_source": BACKFILL_SOURCE,
            "source_table": "suppliers",
            "source_supplier_id": str(supplier.id),
        }

    def _merge_trace_metadata(self, current_metadata: dict | None, supplier: Supplier) -> dict:
        merged = dict(current_metadata or {})
        merged.setdefault("backfill_source", BACKFILL_SOURCE)
        merged.setdefault("source_table", "suppliers")
        merged.setdefault("source_supplier_id", str(supplier.id))
        return merged

    def _derive_coverage_status(self, supplier: Supplier) -> str:
        if supplier.rupe_status and supplier.dgi_cert_status:
            return "strong"
        return "partial"

    def _deterministic_uuid(self, *parts: str) -> uuid.UUID:
        return uuid.uuid5(uuid.NAMESPACE_URL, "|".join(["procurementuy", *parts]))
