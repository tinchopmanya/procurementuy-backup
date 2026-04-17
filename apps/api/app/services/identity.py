from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from sqlalchemy import select

from procurement_db.models import Entity, EntityIdentifier


class IdentifierNormalizationError(ValueError):
    pass


def normalize_generic_identifier(raw_value: str | None) -> str:
    value = " ".join((raw_value or "").split()).strip().upper()
    if not value:
        raise IdentifierNormalizationError("identifier value is required")
    return value


def normalize_rut_uy(raw_value: str | None) -> str:
    digits = "".join(ch for ch in (raw_value or "") if ch.isdigit())
    if not digits:
        raise IdentifierNormalizationError("rut_uy requires digits")
    if len(digits) > 12:
        raise IdentifierNormalizationError("rut_uy cannot exceed 12 digits")
    if len(digits) < 8:
        raise IdentifierNormalizationError("rut_uy is too short")
    normalized = digits.zfill(12)
    if set(normalized) == {"0"}:
        raise IdentifierNormalizationError("rut_uy cannot be all zeros")
    return normalized


def normalize_identifier_value(scheme_code: str, raw_value: str | None) -> str:
    if scheme_code == "rut_uy":
        return normalize_rut_uy(raw_value)
    return normalize_generic_identifier(raw_value)


@dataclass(frozen=True)
class EntityResolutionCandidate:
    entity_id: str
    canonical_name: str | None
    normalized_name: str | None
    identifier_id: str
    scheme_code: str
    normalized_value: str
    is_primary: bool
    review_status: str


@dataclass(frozen=True)
class EntityResolutionResult:
    status: Literal["exact", "needs_review", "not_found"]
    scheme_code: str
    raw_value: str | None
    normalized_value: str | None
    entity_id: str | None
    candidate_count: int
    candidates: list[EntityResolutionCandidate]


class EntityResolutionService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager

    def resolve_exact(self, scheme_code: str, raw_value: str | None) -> EntityResolutionResult:
        normalized_value = normalize_identifier_value(scheme_code, raw_value)
        candidates = self.search_candidates(scheme_code, raw_value)
        if not candidates:
            return EntityResolutionResult(
                status="not_found",
                scheme_code=scheme_code,
                raw_value=raw_value,
                normalized_value=normalized_value,
                entity_id=None,
                candidate_count=0,
                candidates=[],
            )
        if len(candidates) == 1:
            candidate = candidates[0]
            return EntityResolutionResult(
                status="exact",
                scheme_code=scheme_code,
                raw_value=raw_value,
                normalized_value=normalized_value,
                entity_id=candidate.entity_id,
                candidate_count=1,
                candidates=candidates,
            )
        return EntityResolutionResult(
            status="needs_review",
            scheme_code=scheme_code,
            raw_value=raw_value,
            normalized_value=normalized_value,
            entity_id=None,
            candidate_count=len(candidates),
            candidates=candidates,
        )

    def search_candidates(self, scheme_code: str, raw_value: str | None) -> list[EntityResolutionCandidate]:
        normalized_value = normalize_identifier_value(scheme_code, raw_value)
        with self._session_manager.session() as session:
            rows = session.execute(
                select(EntityIdentifier, Entity)
                .join(Entity, Entity.id == EntityIdentifier.entity_id)
                .where(
                    EntityIdentifier.scheme_code == scheme_code,
                    EntityIdentifier.normalized_value == normalized_value,
                    EntityIdentifier.is_active.is_(True),
                )
                .order_by(EntityIdentifier.is_primary.desc(), Entity.canonical_name.asc().nullslast())
            ).all()
        return [
            EntityResolutionCandidate(
                entity_id=str(entity.id),
                canonical_name=entity.canonical_name,
                normalized_name=entity.normalized_name,
                identifier_id=str(identifier.id),
                scheme_code=identifier.scheme_code,
                normalized_value=identifier.normalized_value,
                is_primary=identifier.is_primary,
                review_status=identifier.review_status,
            )
            for identifier, entity in rows
        ]
