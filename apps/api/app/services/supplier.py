from __future__ import annotations

import uuid
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime
import re

from sqlalchemy import desc, func, or_, select

from app.services.identity import EntityResolutionService
from app.schemas.supplier import (
    EntityDetailResponse,
    EntityIdentifierItem,
    EntityProcurementViewResponse,
    SupplierAwardItem,
    SupplierAwardsResponse,
    SupplierDetailResponse,
    SupplierEvidenceItem,
    SupplierFrequentItem,
    SupplierListItem,
)
from app.schemas.tender import (
    TenderEnrichmentResponse,
    TenderSupplierEvidenceDocumentItem,
    TenderSupplierSummary,
    TenderTcrSignalItem,
)
from procurement_db.models import (
    Document,
    DocumentPageText,
    DgiCertificateCheck,
    Entity,
    EntityIdentifier,
    ExtractedFact,
    FxRate,
    Supplier,
    SupplierAwardHistory,
    SupplierView,
    TcrResolution,
    Tender,
)
from procurement_utils.document_targeting import classify_document_targeting, document_priority_context


SUPPLIER_TAX_FACTS = ("supplier_tax_id", "award_supplier_tax_id")
SUPPLIER_NAME_FACTS = ("supplier_name", "award_supplier_name")
GENERIC_SUPPLIER_NAME_TOKENS = {
    "PROVEEDOR",
    "ADJUDICATARIO",
    "CONTRATISTA",
    "CONTRATISTA GENERAL",
    "OFERENTE",
    "PROPONENTE",
    "EMPRESA ADJUDICATARIA",
    "EMPRESA PROVEEDORA",
}
GENERIC_SUPPLIER_NAME_HINTS = (
    " EN CONCEPTO ",
    " DEBERA ",
    " DEBERÁ ",
    " DEBERAN ",
    " DEBERÁN ",
    " QUE ",
    " CUYA OFERTA ",
    " FORMA DE PAGO ",
    " CONDICIONES DE PAGO ",
    " TRABAJOS ADJUDICADOS ",
    " CONFORMIDAD ",
    " PERSONAL ASIGNADO ",
    " CUMPLIMIENTO ",
    " PORCENTAJE ",
    " PRECIO ",
    " MANO DE OBRA ",
    " MATERIALES ",
)
SUPPLIER_NAME_CONNECTOR_TOKENS = {"DE", "DEL", "LA", "LAS", "LOS", "Y", "E"}
STRONG_FACT_REASON_BY_NAME = {
    "award_supplier_tax_id": ("linker_grade", "RUT explicito en contexto de adjudicacion."),
    "supplier_tax_id": ("linker_grade", "RUT explicito en contexto de proveedor."),
    "award_supplier_name": ("strong_candidate", "Razon social explicita en contexto de adjudicacion."),
    "supplier_name": ("strong_candidate", "Razon social explicita en contexto de proveedor."),
}
STRONG_FACT_PRIORITY = {
    "award_supplier_tax_id": 4,
    "supplier_tax_id": 3,
    "award_supplier_name": 2,
    "supplier_name": 1,
}
PUBLIC_BUYER_NAME_HINTS = (
    "MINISTERIO ",
    "INTENDENCIA ",
    "ADMINISTRACION ",
    "BANCO DE PREVISION SOCIAL",
    "BANCO DE LA REPUBLICA",
    "BANCO REPUBLICA",
    "ANCAP",
    "INAU",
    "ASSE",
    "UTE",
    "OSE",
)
BUYER_SIDE_SNIPPET_HINTS = (
    "las facturas deberan contener",
    "las facturas deberán contener",
    "consultas de facturacion",
    "consultas de facturación",
    "datos de facturacion",
    "datos de facturación",
    "empresa:",
    "direccion:",
    "dirección:",
    "razon social:",
    "razón social:",
    "atencion a proveedores",
    "atención a proveedores",
)
SUPPLIER_TEXT_TAX_PATTERNS = (
    re.compile(
        r"(?is)(?:proveedor(?:\s+adjudicado)?|adjudicatario|empresa adjudicataria|empresa proveedora|contratista(?: general)?|raz[oó]n social del proveedor)\D{0,80}(?P<value>\d[\d\.\-]{7,20})"
    ),
    re.compile(
        r"(?is)(?:rut|ruc)\D{0,20}(?P<value>\d[\d\.\-]{7,20})\D{0,80}(?:proveedor(?:\s+adjudicado)?|adjudicatario|empresa adjudicataria|contratista(?: general)?)"
    ),
)
SUPPLIER_TEXT_NAME_PATTERNS = (
    re.compile(
        r"(?is)(?:proveedor(?:\s+adjudicado)?|adjudicatario|empresa adjudicataria|empresa proveedora|contratista(?: general)?|raz[oó]n social del proveedor)\s*[:\-]\s*(?P<value>[A-ZÁÉÍÓÚÑ0-9][A-ZÁÉÍÓÚÑ0-9 .,&/-]{6,140})"
    ),
)
SUPPLIER_EVIDENCE_TERM_PATTERNS = {
    "rut_or_ruc": re.compile(r"(?i)\b(rut|ruc)\b"),
    "supplier_role": re.compile(r"(?i)\b(proveedor|adjudicatario|oferente|contratista)\b"),
    "supplier_name_phrase": re.compile(r"(?i)(raz[oó]n social|empresa adjudicataria|proveedor adjudicatario)"),
}
ARCHIVE_ENTRY_PREFIX_PATTERN = re.compile(r"^\[archive entry:\s*(?P<entry>[^\]]+)\]\s*", re.IGNORECASE)


@dataclass(frozen=True)
class _SupplierResourceContext:
    entity: Entity
    supplier_view: SupplierView | None
    supplier: Supplier | None
    primary_rut_identifier: EntityIdentifier | None


def normalize_spaces(value: str | None) -> str:
    return " ".join((value or "").split()).strip()


def normalize_name(value: str | None) -> str | None:
    cleaned = normalize_spaces(value).upper()
    return cleaned or None


def normalize_tax_id_value(value: str | None) -> str | None:
    digits = "".join(ch for ch in (value or "") if ch.isdigit())
    return digits or None


def normalize_currency(unit: str | None) -> str | None:
    if not unit:
        return None
    mapping = {"uyu": "UYU", "usd": "USD", "eur": "EUR", "ars": "ARS", "brl": "BRL", "ui": "UI", "ur": "UR"}
    return mapping.get(unit.lower(), unit.upper())


def amount_fact_for_rows(rows) -> tuple[float | None, str | None]:
    for row in rows:
        if row.fact_name != "amount_reference":
            continue
        return row.fact_value_num, normalize_currency(row.unit)
    return None, None


def organization_name_for_rows(rows) -> str | None:
    for row in rows:
        if row.fact_name == "organismo":
            return row.fact_value_text or row.fact_value
    return None


def supplier_pairs_for_rows(rows) -> list[tuple[str, str | None, str]]:
    tax_ids = []
    names_by_prefix: dict[str, str] = {}
    for row in rows:
        if row.fact_name in SUPPLIER_NAME_FACTS:
            prefix = "award" if row.fact_name.startswith("award_") else "base"
            names_by_prefix[prefix] = row.fact_value_text or row.fact_value
        if row.fact_name in SUPPLIER_TAX_FACTS:
            prefix = "award" if row.fact_name.startswith("award_") else "base"
            tax_ids.append((row.fact_value, names_by_prefix.get(prefix), row.fact_name))
    return tax_ids


def looks_generic_supplier_name(value: str | None) -> bool:
    raw = normalize_spaces(value)
    normalized = normalize_name(value)
    if not normalized:
        return True
    if normalized in GENERIC_SUPPLIER_NAME_TOKENS:
        return True
    if any(hint in normalized for hint in GENERIC_SUPPLIER_NAME_HINTS):
        return True
    if len(normalized.split()) > 8:
        return True
    tokens = [token.strip(".,;:-") for token in raw.split() if token.strip(".,;:-")]
    alpha_tokens = [token for token in tokens if any(ch.isalpha() for ch in token)]
    if len(alpha_tokens) >= 2:
        valid = 0
        for token in alpha_tokens:
            compact = re.sub(r"[^A-Za-zÁÉÍÓÚÑáéíóúñ]", "", token)
            if not compact:
                continue
            if compact.upper() in SUPPLIER_NAME_CONNECTOR_TOKENS:
                valid += 1
                continue
            if compact.isupper() or compact.istitle():
                valid += 1
        if valid < max(2, len(alpha_tokens) - 1):
            return True
    return len(normalized.split()) <= 1 and normalized in {"EMPRESA", "PROVEEDOR", "ADJUDICATARIO"}


def looks_public_buyer_name(value: str | None) -> bool:
    normalized = normalize_name(value)
    if not normalized:
        return False
    return any(hint in normalized for hint in PUBLIC_BUYER_NAME_HINTS)


def strongest_fact_grade_and_reason(
    fact_name: str | None,
    fact_value: str | None,
    *,
    session=None,
    organization_name: str | None = None,
) -> tuple[str | None, str | None]:
    if not fact_name:
        return None, None
    grade, reason = STRONG_FACT_REASON_BY_NAME.get(fact_name, ("strong_candidate", "Fact supplier extraido con evidencia trazable."))
    if fact_name in SUPPLIER_NAME_FACTS and session is not None:
        supplier = _exact_supplier_match_by_name(session, fact_value, organization_name=organization_name)
        if supplier is not None:
            return "linker_grade", f"{reason.rstrip('.')} Match exacto unico contra RUPE."
    return grade, reason


def _exact_supplier_match_by_name(session, raw_name: str | None, organization_name: str | None = None) -> Supplier | None:
    normalized = normalize_name(raw_name)
    if not normalized or looks_generic_supplier_name(normalized):
        return None
    if organization_name and normalized == normalize_name(organization_name):
        return None
    if looks_public_buyer_name(normalized):
        return None
    matches = session.scalars(select(Supplier).where(Supplier.normalized_name == normalized).limit(2)).all()
    if len(matches) != 1:
        return None
    return matches[0]


def _looks_buyer_side_context(
    source_snippet: str | None,
    *,
    organization_name: str | None = None,
    supplier_name: str | None = None,
) -> bool:
    compact = normalize_spaces(source_snippet).lower()
    if compact and any(hint in compact for hint in BUYER_SIDE_SNIPPET_HINTS):
        return True
    normalized_org = normalize_name(organization_name)
    normalized_supplier = normalize_name(supplier_name)
    if normalized_org and normalized_supplier and normalized_org == normalized_supplier:
        return True
    return False


def _history_stats_by_tax_id(session, tax_ids: list[str]) -> dict[str, dict]:
    if not tax_ids:
        return {}
    rows = session.execute(
        select(
            SupplierAwardHistory.supplier_tax_id,
            func.count(SupplierAwardHistory.id).label("award_count"),
            func.max(SupplierAwardHistory.award_date).label("last_activity_at"),
            func.sum(SupplierAwardHistory.amount_uyu).label("historical_amount_uyu"),
        )
        .where(SupplierAwardHistory.supplier_tax_id.in_(tax_ids))
        .group_by(SupplierAwardHistory.supplier_tax_id)
    ).all()
    return {
        row.supplier_tax_id: {
            "historical_award_count": int(row.award_count),
            "historical_last_activity_at": row.last_activity_at.isoformat() if row.last_activity_at else None,
            "historical_amount_uyu": round(float(row.historical_amount_uyu), 2) if row.historical_amount_uyu is not None else None,
        }
        for row in rows
    }


def _document_supplier_evidence_items(session, tender_id: uuid.UUID, organization_name: str | None = None) -> list[dict]:
    rows = session.execute(
        select(
            Document.id,
            Document.file_name,
            Document.document_type,
            Document.title,
            Document.metadata_json.label("document_metadata_json"),
            Document.text_extraction_status,
            Document.source_url,
            DocumentPageText.text_content,
            DocumentPageText.metadata_json.label("page_metadata_json"),
            ExtractedFact.fact_name,
            ExtractedFact.source_snippet,
            ExtractedFact.fact_value_text,
            ExtractedFact.fact_value,
            ExtractedFact.confidence,
        )
        .join(DocumentPageText, DocumentPageText.document_id == Document.id, isouter=True)
        .join(ExtractedFact, ExtractedFact.document_id == Document.id, isouter=True)
        .where(Document.tender_id == tender_id)
        .order_by(Document.downloaded_at.desc().nullslast(), Document.created_at.desc(), DocumentPageText.page_number.asc())
    ).all()
    by_document: dict[uuid.UUID, dict] = {}
    for row in rows:
        current = by_document.setdefault(
            row.id,
            {
                "document_id": row.id,
                "file_name": row.file_name,
                "document_type": row.document_type,
                "title": row.title,
                "document_metadata_json": row.document_metadata_json or {},
                "text_extraction_status": row.text_extraction_status,
                "source_url": row.source_url,
                "matched_terms": set(),
                "supplier_fact_names": set(),
                "buyer_context_hits": 0,
                "strongest_supplier_fact_name": None,
                "strongest_supplier_fact_confidence_raw": None,
                "strongest_supplier_fact_confidence": None,
                "strongest_supplier_fact_snippet": None,
                "strongest_supplier_fact_value": None,
                "strongest_supplier_fact_grade": None,
                "strongest_supplier_fact_reason": None,
                "targeting_entry_name": None,
                "targeting_entry_bucket": None,
                "targeting_entry_rank": None,
                "targeting_entry_resolution_classification": None,
                "targeting": classify_document_targeting(
                    document_type=row.document_type,
                    file_name=row.file_name,
                    title=row.title,
                    source_label=(row.document_metadata_json or {}).get("source_label"),
                    link_text=(row.document_metadata_json or {}).get("source_link_text"),
                    link_context=(row.document_metadata_json or {}).get("source_link_context"),
                ),
            },
        )
        if row.text_content:
            entry_metadata = row.page_metadata_json or {}
            entry_name = entry_metadata.get("archive_entry_name")
            if not entry_name:
                match = ARCHIVE_ENTRY_PREFIX_PATTERN.match(row.text_content)
                if match:
                    entry_name = normalize_spaces(match.group("entry"))
            if entry_name:
                entry_targeting = classify_document_targeting(
                    document_type=row.document_type,
                    file_name=row.file_name,
                    title=row.title,
                    source_label=(row.document_metadata_json or {}).get("source_label"),
                    link_text=(row.document_metadata_json or {}).get("source_link_text"),
                    link_context=(row.document_metadata_json or {}).get("source_link_context"),
                    entry_name=entry_name,
                )
                if (
                    entry_targeting.targeting_priority < current["targeting"].targeting_priority
                    or (
                        entry_targeting.targeting_priority == current["targeting"].targeting_priority
                        and current["targeting_entry_name"] is None
                    )
                ):
                    current["targeting"] = entry_targeting
                    current["targeting_entry_name"] = entry_name
                    current["targeting_entry_bucket"] = entry_metadata.get("targeting_bucket") or entry_targeting.targeting_label
                    current["targeting_entry_rank"] = entry_metadata.get("archive_entry_rank")
                    current["targeting_entry_resolution_classification"] = entry_metadata.get("resolution_classification") or entry_targeting.resolution_classification
            if current.get("targeting_entry_bucket") is None and entry_metadata.get("targeting_bucket"):
                current["targeting_entry_bucket"] = entry_metadata.get("targeting_bucket")
            if current.get("targeting_entry_rank") is None and entry_metadata.get("archive_entry_rank"):
                current["targeting_entry_rank"] = entry_metadata.get("archive_entry_rank")
            if current.get("targeting_entry_resolution_classification") is None and entry_metadata.get("resolution_classification"):
                current["targeting_entry_resolution_classification"] = entry_metadata.get("resolution_classification")
        if row.fact_name in (*SUPPLIER_TAX_FACTS, *SUPPLIER_NAME_FACTS):
            supplier_name = row.fact_value_text or row.fact_value
            if row.fact_name in SUPPLIER_NAME_FACTS and looks_generic_supplier_name(supplier_name):
                continue
            if _looks_buyer_side_context(
                row.source_snippet,
                organization_name=organization_name,
                supplier_name=supplier_name if row.fact_name in SUPPLIER_NAME_FACTS else None,
            ):
                current["buyer_context_hits"] += 1
            else:
                current["supplier_fact_names"].add(row.fact_name)
                confidence = float(row.confidence or 0.0)
                current_confidence_raw = current["strongest_supplier_fact_confidence_raw"]
                current_priority = STRONG_FACT_PRIORITY.get(current["strongest_supplier_fact_name"], 0)
                candidate_priority = STRONG_FACT_PRIORITY.get(row.fact_name, 0)
                if (
                    current_confidence_raw is None
                    or confidence > current_confidence_raw
                    or (
                        abs(confidence - current_confidence_raw) < 1e-9
                        and candidate_priority > current_priority
                    )
                    or (
                        candidate_priority > current_priority
                        and confidence >= (current_confidence_raw - 0.01)
                    )
                    or (
                        round(confidence, 2) == round(current_confidence_raw, 2)
                        and candidate_priority > current_priority
                    )
                ):
                    grade, reason = strongest_fact_grade_and_reason(
                        row.fact_name,
                        row.fact_value_text or row.fact_value,
                        session=session,
                        organization_name=organization_name,
                    )
                    current["strongest_supplier_fact_name"] = row.fact_name
                    current["strongest_supplier_fact_confidence_raw"] = confidence
                    current["strongest_supplier_fact_confidence"] = round(confidence, 2)
                    current["strongest_supplier_fact_snippet"] = row.source_snippet
                    current["strongest_supplier_fact_value"] = row.fact_value_text or row.fact_value
                    current["strongest_supplier_fact_grade"] = grade
                    current["strongest_supplier_fact_reason"] = reason
        if row.text_content:
            for label, pattern in SUPPLIER_EVIDENCE_TERM_PATTERNS.items():
                if pattern.search(row.text_content):
                    current["matched_terms"].add(label)
    items = []
    for current in by_document.values():
        supplier_fact_names = sorted(current["supplier_fact_names"])
        matched_terms = sorted(current["matched_terms"])
        targeting = current["targeting"]
        if supplier_fact_names:
            evidence_status = "supplier_fact"
            evidence_score = 100 if targeting.adjudication_candidate else 95
        elif current["buyer_context_hits"]:
            evidence_status = "buyer_context_only"
            evidence_score = 15
        elif matched_terms:
            evidence_status = "supplier_terms_only"
            evidence_score = 75 if targeting.adjudication_candidate else 65 if "rut_or_ruc" in matched_terms and "supplier_role" in matched_terms else 40
        else:
            evidence_status = "no_supplier_evidence"
            evidence_score = 5 if targeting.adjudication_candidate else 0
        items.append(
            {
                "document_id": current["document_id"],
                "file_name": current["file_name"],
                "document_type": current["document_type"],
                "source_title": current["document_metadata_json"].get("source_title") or current["title"],
                "source_label": current["document_metadata_json"].get("source_label"),
                "source_link_context": current["document_metadata_json"].get("source_link_context"),
                "text_extraction_status": current["text_extraction_status"],
                "evidence_status": evidence_status,
                "evidence_score": evidence_score,
                "adjudication_candidate": targeting.adjudication_candidate,
                "adjudication_hint": targeting.adjudication_hint,
                "resolution_classification": targeting.resolution_classification,
                "resolution_reason": targeting.resolution_reason,
                "targeting_entry_name": current["targeting_entry_name"],
                "targeting_entry_bucket": current.get("targeting_entry_bucket"),
                "targeting_entry_rank": current.get("targeting_entry_rank"),
                "targeting_entry_resolution_classification": current.get("targeting_entry_resolution_classification"),
                "targeting_reasons": targeting.targeting_reasons,
                "matched_terms": matched_terms,
                "supplier_fact_names": supplier_fact_names,
                "low_value_document": targeting.low_value_document,
                "low_value_reason": targeting.low_value_reason,
                "strongest_supplier_fact_name": current["strongest_supplier_fact_name"],
                "strongest_supplier_fact_confidence": current["strongest_supplier_fact_confidence"],
                "strongest_supplier_fact_value": current["strongest_supplier_fact_value"],
                "strongest_supplier_fact_grade": current["strongest_supplier_fact_grade"],
                "strongest_supplier_fact_reason": current["strongest_supplier_fact_reason"],
                "strongest_supplier_fact_snippet": current["strongest_supplier_fact_snippet"],
                "source_url": current["source_url"],
            }
        )
    items.sort(
        key=lambda item: (
            0 if item["strongest_supplier_fact_grade"] == "linker_grade" else 1,
            document_priority_context(
                document_type=item["document_type"],
                file_name=item["file_name"],
                title=item["source_title"],
                metadata_json={
                    "source_label": item["source_label"],
                    "source_link_context": item["source_link_context"],
                    "archive_entry_summaries": (
                        [
                            {
                                "entry_name": item["targeting_entry_name"],
                                "entry_rank": item["targeting_entry_rank"],
                                "targeting_bucket": item["targeting_entry_bucket"],
                                "resolution_classification": item["targeting_entry_resolution_classification"],
                                "resolution_reason": item["resolution_reason"],
                                "targeting_reasons": item["targeting_reasons"],
                            }
                        ]
                        if item["targeting_entry_name"]
                        else []
                    ),
                },
            ).targeting_priority,
            -(item["evidence_score"] or 0),
            item["targeting_entry_rank"] if item["targeting_entry_rank"] is not None else 9999,
            item["file_name"],
        )
    )
    return items


def _resolve_tender_suppliers(session, tender_id: uuid.UUID, current_rows: list, organization_name: str | None, allow_text_resolution: bool) -> list[dict]:
    resolved: list[dict] = []
    seen_tax_ids: set[str] = set()
    name_rows_by_prefix: dict[str, object] = {}
    for row in current_rows:
        if row.fact_name in SUPPLIER_NAME_FACTS:
            prefix = "award" if row.fact_name.startswith("award_") else "base"
            name_rows_by_prefix[prefix] = row

    for row in current_rows:
        if row.fact_name not in SUPPLIER_TAX_FACTS:
            continue
        prefix = "award" if row.fact_name.startswith("award_") else "base"
        tax_id = normalize_tax_id_value(row.fact_value)
        if not tax_id or tax_id in seen_tax_ids:
            continue
        supplier = session.scalar(select(Supplier).where(Supplier.tax_id == tax_id))
        paired_name = name_rows_by_prefix.get(prefix)
        if paired_name and looks_generic_supplier_name(paired_name.fact_value_text or paired_name.fact_value):
            paired_name = None
        supplier_name = supplier.name if supplier else ((paired_name.fact_value_text or paired_name.fact_value) if paired_name else None)
        if _looks_buyer_side_context(
            row.source_snippet,
            organization_name=organization_name,
            supplier_name=supplier_name,
        ):
            continue
        resolved.append(
            {
                "tax_id": tax_id,
                "name": supplier.name if supplier else supplier_name,
                "normalized_name": supplier.normalized_name if supplier else normalize_name(supplier_name),
                "rupe_status": supplier.rupe_status if supplier else None,
                "dgi_cert_status": supplier.dgi_cert_status if supplier else None,
                "source_fact": row.fact_name,
                "source_snippet": row.source_snippet,
                "link_basis": "fact_tax_id",
                "link_confidence": round(float(row.confidence or 0.98), 2),
                "link_note": "RUT/RUC identificado en fact estructurado.",
            }
        )
        seen_tax_ids.add(tax_id)

    if resolved:
        return resolved

    for row in current_rows:
        if row.fact_name not in SUPPLIER_NAME_FACTS:
            continue
        if looks_generic_supplier_name(row.fact_value_text or row.fact_value):
            continue
        if _looks_buyer_side_context(row.source_snippet, organization_name=organization_name, supplier_name=row.fact_value_text or row.fact_value):
            continue
        supplier = _exact_supplier_match_by_name(session, row.fact_value_text or row.fact_value, organization_name=organization_name)
        if supplier is None or supplier.tax_id in seen_tax_ids:
            continue
        resolved.append(
            {
                "tax_id": supplier.tax_id,
                "name": supplier.name,
                "normalized_name": supplier.normalized_name,
                "rupe_status": supplier.rupe_status,
                "dgi_cert_status": supplier.dgi_cert_status,
                "source_fact": row.fact_name,
                "source_snippet": row.source_snippet,
                "link_basis": "fact_name_exact_rupe",
                "link_confidence": round(min(float(row.confidence or 0.74), 0.74), 2),
                "link_note": "Match exacto por nombre contra RUPE; sin tax_id explicito en facts.",
            }
        )
        seen_tax_ids.add(supplier.tax_id)

    if resolved or not allow_text_resolution:
        return resolved

    text_rows = session.execute(
        select(DocumentPageText.page_number, DocumentPageText.text_content)
        .join(Document, Document.id == DocumentPageText.document_id)
        .where(Document.tender_id == tender_id)
        .order_by(DocumentPageText.page_number.asc())
    ).all()
    for row in text_rows:
        compact = normalize_spaces(row.text_content or "")
        if not compact:
            continue
        for pattern in SUPPLIER_TEXT_TAX_PATTERNS:
            match = pattern.search(compact)
            if not match:
                continue
            tax_id = normalize_tax_id_value(match.group("value"))
            if not tax_id or tax_id in seen_tax_ids:
                continue
            supplier = session.scalar(select(Supplier).where(Supplier.tax_id == tax_id))
            if supplier is None:
                continue
            resolved.append(
                {
                    "tax_id": supplier.tax_id,
                    "name": supplier.name,
                    "normalized_name": supplier.normalized_name,
                    "rupe_status": supplier.rupe_status,
                    "dgi_cert_status": supplier.dgi_cert_status,
                    "source_fact": "page_text",
                    "source_snippet": compact[max(0, match.start() - 80) : min(len(compact), match.end() + 80)],
                    "link_basis": "document_text_tax_id",
                    "link_confidence": 0.86,
                    "link_note": "RUT/RUC identificado directamente en texto del documento con etiqueta de supplier.",
                }
            )
            seen_tax_ids.add(supplier.tax_id)
            break
        if resolved:
            return resolved

        for pattern in SUPPLIER_TEXT_NAME_PATTERNS:
            match = pattern.search(compact)
            if not match:
                continue
            supplier = _exact_supplier_match_by_name(session, match.group("value"), organization_name=organization_name)
            if supplier is None or supplier.tax_id in seen_tax_ids:
                continue
            resolved.append(
                {
                    "tax_id": supplier.tax_id,
                    "name": supplier.name,
                    "normalized_name": supplier.normalized_name,
                    "rupe_status": supplier.rupe_status,
                    "dgi_cert_status": supplier.dgi_cert_status,
                    "source_fact": "page_text",
                    "source_snippet": compact[max(0, match.start() - 80) : min(len(compact), match.end() + 80)],
                    "link_basis": "document_text_name_exact_rupe",
                    "link_confidence": 0.68,
                    "link_note": "Match exacto por nombre contra RUPE desde texto del documento; se muestra como vinculacion conservadora.",
                }
            )
            seen_tax_ids.add(supplier.tax_id)
            return resolved

    return resolved


class SupplierQueryService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager
        self._entity_resolution_service = EntityResolutionService(session_manager)

    def list_suppliers(self, limit: int = 50, offset: int = 0, search: str | None = None) -> list[SupplierListItem]:
        with self._session_manager.session() as session:
            query = select(Supplier).order_by(func.coalesce(Supplier.name, "").asc(), Supplier.tax_id.asc()).offset(offset).limit(limit)
            if search:
                needle = f"%{search.strip().upper()}%"
                query = (
                    select(Supplier)
                    .where(or_(func.upper(Supplier.tax_id).like(needle), func.upper(func.coalesce(Supplier.name, "")).like(needle)))
                    .order_by(func.coalesce(Supplier.name, "").asc(), Supplier.tax_id.asc())
                    .offset(offset)
                    .limit(limit)
                )
            suppliers = session.scalars(query).all()
            tax_ids = [item.tax_id for item in suppliers]
            stats = self._supplier_relation_stats(session, tax_ids)

        items = []
        for supplier in suppliers:
            current = stats.get(supplier.tax_id, {})
            items.append(
                SupplierListItem(
                    tax_id=supplier.tax_id,
                    name=supplier.name,
                    normalized_name=supplier.normalized_name,
                    rupe_status=supplier.rupe_status,
                    dgi_cert_status=supplier.dgi_cert_status,
                    tender_count=current.get("tender_count", 0),
                    award_count=current.get("award_count", 0),
                    last_activity_at=supplier.last_activity_at or current.get("last_activity_at"),
                )
            )
        return items

    def get_supplier(self, rut: str) -> SupplierDetailResponse:
        normalized_rut = normalize_tax_id_value(rut)
        try:
            return self.get_supplier_by_entity_id(self._resolve_entity_id_by_rut(rut))
        except LookupError:
            if not normalized_rut:
                raise
            return self._get_supplier_legacy_by_rut(normalized_rut)

    def get_supplier_by_entity_id(self, supplier_view_id: str) -> SupplierDetailResponse:
        with self._session_manager.session() as session:
            context = self._get_supplier_resource_context(session, supplier_view_id)
            tax_id = self._preferred_tax_id(context)
            stats = self._supplier_relation_stats(session, [tax_id]).get(tax_id, {}) if tax_id else {}
            evidence = self._supplier_evidence(session, context.supplier, tax_id=tax_id)
            supplier = context.supplier
            supplier_view = context.supplier_view
            dgi_status = (supplier.dgi_cert_status if supplier else None) or (supplier_view.dgi_cert_status if supplier_view else None)
            return SupplierDetailResponse(
                tax_id=tax_id or "",
                name=(supplier.name if supplier else None) or (supplier_view.canonical_name if supplier_view else None) or context.entity.canonical_name,
                normalized_name=(supplier.normalized_name if supplier else None)
                or (supplier_view.normalized_name if supplier_view else None)
                or context.entity.normalized_name,
                rupe_status=(supplier.rupe_status if supplier else None) or (supplier_view.rupe_status if supplier_view else None),
                rupe_country=supplier.rupe_country if supplier else None,
                rupe_address=supplier.rupe_address if supplier else None,
                rupe_locality=supplier.rupe_locality if supplier else None,
                rupe_department=supplier.rupe_department if supplier else None,
                rupe_updated_at=supplier.rupe_updated_at if supplier else None,
                dgi_cert_status=dgi_status,
                dgi_cert_issue_date=supplier.dgi_cert_issue_date if supplier else None,
                dgi_cert_expiry_date=supplier.dgi_cert_expiry_date if supplier else None,
                dgi_denomination=supplier.dgi_denomination if supplier else None,
                dgi_fiscal_address=supplier.dgi_fiscal_address if supplier else None,
                dgi_checked_at=supplier.dgi_checked_at if supplier else None,
                dgi_status_note=self._dgi_status_note(dgi_status),
                tender_count=stats.get("tender_count", 0),
                award_count=stats.get("award_count", 0),
                historical_amount_uyu=stats.get("historical_amount_uyu"),
                last_activity_at=(supplier.last_activity_at if supplier else None)
                or (supplier_view.last_activity_at if supplier_view else None)
                or stats.get("last_activity_at"),
                frequent_organizations=[
                    SupplierFrequentItem(value=value, count=count) for value, count in stats.get("frequent_organizations", [])[:5]
                ],
                frequent_categories=[
                    SupplierFrequentItem(value=value, count=count) for value, count in stats.get("frequent_categories", [])[:5]
                ],
                evidence=evidence,
            )

    def get_entity(self, entity_id: str) -> EntityDetailResponse:
        with self._session_manager.session() as session:
            context = self._get_supplier_resource_context(session, entity_id)
            identifiers = session.scalars(
                select(EntityIdentifier)
                .where(EntityIdentifier.entity_id == context.entity.id)
                .order_by(EntityIdentifier.is_primary.desc(), EntityIdentifier.created_at.asc())
            ).all()
            tax_id = self._preferred_tax_id(context)
            procurement = None
            if context.supplier_view is not None:
                procurement = EntityProcurementViewResponse(
                    supplier_view_id=str(context.supplier_view.id),
                    entity_id=str(context.entity.id),
                    supplier_id=str(context.supplier_view.supplier_id) if context.supplier_view.supplier_id else None,
                    tax_id=tax_id,
                    canonical_name=context.supplier_view.canonical_name or context.entity.canonical_name,
                    normalized_name=context.supplier_view.normalized_name or context.entity.normalized_name,
                    rupe_status=context.supplier_view.rupe_status,
                    dgi_cert_status=context.supplier_view.dgi_cert_status,
                    coverage_status=context.supplier_view.coverage_status,
                    last_activity_at=context.supplier_view.last_activity_at,
                )
            return EntityDetailResponse(
                entity_id=str(context.entity.id),
                entity_type=context.entity.entity_type,
                canonical_name=context.entity.canonical_name,
                normalized_name=context.entity.normalized_name,
                lifecycle_status=context.entity.lifecycle_status,
                identifiers=[
                    EntityIdentifierItem(
                        id=str(identifier.id),
                        scheme_code=identifier.scheme_code,
                        raw_value=identifier.raw_value,
                        normalized_value=identifier.normalized_value,
                        is_primary=identifier.is_primary,
                        is_active=identifier.is_active,
                        review_status=identifier.review_status,
                    )
                    for identifier in identifiers
                ],
                procurement=procurement,
            )

    def list_supplier_awards(self, rut: str, limit: int = 100, offset: int = 0) -> list[SupplierAwardItem]:
        normalized_rut = normalize_tax_id_value(rut)
        try:
            return self.list_supplier_awards_by_entity_id(self._resolve_entity_id_by_rut(rut), limit=limit, offset=offset)
        except LookupError:
            if not normalized_rut:
                return []
            return self._list_supplier_awards_legacy(normalized_rut, limit=limit, offset=offset)

    def list_supplier_awards_by_entity_id(self, supplier_view_id: str, limit: int = 100, offset: int = 0) -> list[SupplierAwardItem]:
        with self._session_manager.session() as session:
            context = self._get_supplier_resource_context(session, supplier_view_id)
            tax_id = self._preferred_tax_id(context)
            if not tax_id:
                return []
            items = self._history_award_items(session, tax_id)
            items.extend(self._fact_award_items(session, tax_id))
            items.sort(key=lambda item: item.published_at or datetime.min.replace(tzinfo=UTC), reverse=True)
            return items[offset : offset + limit]

    def _resolve_entity_id_by_rut(self, rut: str) -> str:
        result = self._entity_resolution_service.resolve_exact("rut_uy", rut)
        if result.status != "exact" or result.entity_id is None:
            raise LookupError("supplier not resolved")
        return result.entity_id

    def _get_supplier_legacy_by_rut(self, tax_id: str) -> SupplierDetailResponse:
        with self._session_manager.session() as session:
            supplier = session.scalar(select(Supplier).where(Supplier.tax_id == tax_id))
            if supplier is None:
                raise LookupError("supplier not found")
            stats = self._supplier_relation_stats(session, [tax_id]).get(tax_id, {})
            dgi_status = supplier.dgi_cert_status
            return SupplierDetailResponse(
                tax_id=supplier.tax_id,
                name=supplier.name,
                normalized_name=supplier.normalized_name,
                rupe_status=supplier.rupe_status,
                rupe_country=supplier.rupe_country,
                rupe_address=supplier.rupe_address,
                rupe_locality=supplier.rupe_locality,
                rupe_department=supplier.rupe_department,
                rupe_updated_at=supplier.rupe_updated_at,
                dgi_cert_status=dgi_status,
                dgi_cert_issue_date=supplier.dgi_cert_issue_date,
                dgi_cert_expiry_date=supplier.dgi_cert_expiry_date,
                dgi_denomination=supplier.dgi_denomination,
                dgi_fiscal_address=supplier.dgi_fiscal_address,
                dgi_checked_at=supplier.dgi_checked_at,
                dgi_status_note=self._dgi_status_note(dgi_status),
                tender_count=stats.get("tender_count", 0),
                award_count=stats.get("award_count", 0),
                historical_amount_uyu=stats.get("historical_amount_uyu"),
                last_activity_at=supplier.last_activity_at or stats.get("last_activity_at"),
                frequent_organizations=[
                    SupplierFrequentItem(value=value, count=count)
                    for value, count in stats.get("frequent_organizations", [])[:5]
                ],
                frequent_categories=[
                    SupplierFrequentItem(value=value, count=count)
                    for value, count in stats.get("frequent_categories", [])[:5]
                ],
                evidence=self._supplier_evidence(session, supplier, tax_id=tax_id),
            )

    def _list_supplier_awards_legacy(self, tax_id: str, *, limit: int, offset: int) -> list[SupplierAwardItem]:
        with self._session_manager.session() as session:
            items = self._history_award_items(session, tax_id)
            items.extend(self._fact_award_items(session, tax_id))
            items.sort(key=lambda item: item.published_at or datetime.min.replace(tzinfo=UTC), reverse=True)
            return items[offset : offset + limit]

    def _get_supplier_resource_context(self, session, supplier_view_id: str) -> _SupplierResourceContext:
        try:
            entity_uuid = uuid.UUID(str(supplier_view_id))
        except ValueError as exc:
            raise LookupError("supplier not found") from exc
        entity = session.get(Entity, entity_uuid)
        if entity is None:
            raise LookupError("supplier not found")
        supplier_view = session.scalar(
            select(SupplierView).where(
                or_(
                    SupplierView.id == entity_uuid,
                    SupplierView.entity_id == entity_uuid,
                )
            )
        )
        supplier = None
        if supplier_view is not None and supplier_view.supplier_id is not None:
            supplier = session.get(Supplier, supplier_view.supplier_id)
        primary_rut_identifier = session.scalar(
            select(EntityIdentifier)
            .where(
                EntityIdentifier.entity_id == entity_uuid,
                EntityIdentifier.scheme_code == "rut_uy",
                EntityIdentifier.is_active.is_(True),
                EntityIdentifier.is_primary.is_(True),
            )
            .limit(1)
        )
        return _SupplierResourceContext(
            entity=entity,
            supplier_view=supplier_view,
            supplier=supplier,
            primary_rut_identifier=primary_rut_identifier,
        )

    def _preferred_tax_id(self, context: _SupplierResourceContext) -> str | None:
        if context.primary_rut_identifier is not None:
            return context.primary_rut_identifier.normalized_value
        if context.supplier_view is not None and context.supplier_view.supplier_tax_id:
            return normalize_tax_id_value(context.supplier_view.supplier_tax_id)
        if context.supplier is not None:
            return normalize_tax_id_value(context.supplier.tax_id)
        return None

    def _supplier_evidence(self, session, supplier: Supplier | None, *, tax_id: str | None) -> list[SupplierEvidenceItem]:
        evidence: list[SupplierEvidenceItem] = []
        if supplier is not None and supplier.rupe_updated_at:
            evidence.append(
                SupplierEvidenceItem(
                    source_type="rupe",
                    label="Snapshot RUPE vigente",
                    checked_at=supplier.rupe_updated_at,
                    source_url=supplier.rupe_metadata_json.get("resource_url"),
                    detail=supplier.rupe_metadata_json.get("resource_name"),
                )
            )
        latest_dgi = None
        if tax_id:
            latest_dgi = session.scalar(
                select(DgiCertificateCheck)
                .where(DgiCertificateCheck.tax_id == tax_id)
                .order_by(DgiCertificateCheck.checked_at.desc())
                .limit(1)
            )
        if latest_dgi is not None:
            evidence.append(
                SupplierEvidenceItem(
                    source_type="dgi",
                    label="Ultima consulta DGI",
                    checked_at=latest_dgi.checked_at,
                    source_url=latest_dgi.source_url,
                    detail=latest_dgi.error_detail or latest_dgi.status,
                )
            )
        return evidence

    def _dgi_status_note(self, status: str | None) -> str | None:
        if not status:
            return None
        notes = {
            "valid": "Consulta DGI valida y utilizable.",
            "official_service_fault": "El servicio oficial DGI respondio fault SOAP; estado degradado y no utilizable como senal positiva.",
            "integration_blocked_signature_required": "El endpoint oficial DGI exige capacidades no disponibles en esta integracion actual.",
            "lookup_failed": "La consulta DGI fallo y quedo auditada; no se usa como senal positiva.",
            "response_unclassified": "La respuesta DGI no pudo clasificarse con certeza; queda solo como evidencia auditada.",
        }
        return notes.get(status, f"Estado DGI {status} sin clasificacion adicional.")

    def _supplier_relation_stats(self, session, tax_ids: list[str]) -> dict[str, dict]:
        if not tax_ids:
            return {}
        rows = session.execute(
            select(
                ExtractedFact.fact_value,
                Tender.id,
                Tender.published_at,
                Tender.closing_at,
                Tender.procurement_method,
                ExtractedFact.fact_name,
                ExtractedFact.fact_value_text,
            )
            .join(Document, Document.id == ExtractedFact.document_id)
            .join(Tender, Tender.id == Document.tender_id)
            .where(ExtractedFact.fact_name.in_(SUPPLIER_TAX_FACTS), ExtractedFact.fact_value.in_(tax_ids))
        ).all()
        organizations = session.execute(
            select(
                ExtractedFact.fact_value,
                Tender.id,
                ExtractedFact.fact_value_text,
            )
            .join(Document, Document.id == ExtractedFact.document_id)
            .join(Tender, Tender.id == Document.tender_id)
            .where(ExtractedFact.fact_name == "organismo", Tender.id.in_([row.id for row in rows]))
        ).all() if rows else []
        org_by_tender = {row.id: row.fact_value_text for row in organizations}
        stats: dict[str, dict] = {}
        tender_ids_seen: dict[str, set[uuid.UUID]] = defaultdict(set)
        award_ids_seen: dict[str, set[uuid.UUID]] = defaultdict(set)
        org_counter: dict[str, Counter] = defaultdict(Counter)
        category_counter: dict[str, Counter] = defaultdict(Counter)
        last_activity: dict[str, datetime | None] = {}
        for row in rows:
            tender_ids_seen[row.fact_value].add(row.id)
            if row.fact_name.startswith("award_"):
                award_ids_seen[row.fact_value].add(row.id)
            if org_by_tender.get(row.id):
                org_counter[row.fact_value][org_by_tender[row.id]] += 1
            if row.procurement_method:
                category_counter[row.fact_value][row.procurement_method] += 1
            current_date = (row.closing_at or row.published_at)
            if current_date and (last_activity.get(row.fact_value) is None or current_date > last_activity[row.fact_value]):
                last_activity[row.fact_value] = current_date
        history_rows = session.execute(
            select(
                SupplierAwardHistory.id,
                SupplierAwardHistory.supplier_tax_id,
                SupplierAwardHistory.buyer_name,
                SupplierAwardHistory.award_date,
                SupplierAwardHistory.amount_uyu,
            )
            .where(SupplierAwardHistory.supplier_tax_id.in_(tax_ids))
        ).all()
        historical_amount_uyu: dict[str, float] = defaultdict(float)
        for row in history_rows:
            award_ids_seen[row.supplier_tax_id].add(row.id)
            if row.buyer_name:
                org_counter[row.supplier_tax_id][row.buyer_name] += 1
            if row.award_date and (last_activity.get(row.supplier_tax_id) is None or row.award_date > last_activity[row.supplier_tax_id]):
                last_activity[row.supplier_tax_id] = row.award_date
            if row.amount_uyu is not None:
                historical_amount_uyu[row.supplier_tax_id] += row.amount_uyu
        for tax_id in tax_ids:
            stats[tax_id] = {
                "tender_count": len(tender_ids_seen[tax_id]),
                "award_count": len(award_ids_seen[tax_id]),
                "frequent_organizations": org_counter[tax_id].most_common(5),
                "frequent_categories": category_counter[tax_id].most_common(5),
                "last_activity_at": last_activity.get(tax_id),
                "historical_amount_uyu": round(historical_amount_uyu[tax_id], 2) if historical_amount_uyu[tax_id] else None,
            }
        return stats

    def _history_award_items(self, session, tax_id: str) -> list[SupplierAwardItem]:
        rows = session.scalars(
            select(SupplierAwardHistory)
            .where(SupplierAwardHistory.supplier_tax_id == tax_id)
            .order_by(SupplierAwardHistory.award_date.desc().nullslast(), SupplierAwardHistory.created_at.desc())
        ).all()
        return [
            SupplierAwardItem(
                tender_id=row.ocid,
                tender_external_id=row.ocid,
                tender_title=row.award_title or row.ocid,
                relation_type="award_history",
                source_type="arce_ocds_historico",
                organization_name=row.buyer_name,
                published_at=row.award_date,
                closing_at=None,
                award_status=row.award_status,
                amount_reference=row.amount,
                amount_currency=row.amount_currency,
                amount_uyu=row.amount_uyu,
                amount_uyu_rate_date=row.amount_uyu_rate_date,
                amount_calc_mode=row.amount_calc_mode,
                source_url=row.source_url,
                award_document_url=row.award_document_url,
            )
            for row in rows
        ]

    def _fact_award_items(self, session, tax_id: str) -> list[SupplierAwardItem]:
        rows = session.execute(
            select(
                Tender.id,
                Tender.external_id,
                Tender.title,
                Tender.published_at,
                Tender.closing_at,
                ExtractedFact.fact_name,
            )
            .join(Document, Document.tender_id == Tender.id)
            .join(ExtractedFact, ExtractedFact.document_id == Document.id)
            .where(ExtractedFact.fact_name.in_(SUPPLIER_TAX_FACTS), ExtractedFact.fact_value == tax_id)
            .order_by(desc(Tender.published_at), desc(Tender.created_at))
        ).all()
        enrichment = collect_tender_enrichment_map(session, [row.id for row in rows])
        items = []
        for row in rows:
            current = enrichment.get(row.id, {})
            items.append(
                SupplierAwardItem(
                    tender_id=str(row.id),
                    tender_external_id=row.external_id,
                    tender_title=row.title,
                    relation_type="award" if row.fact_name.startswith("award_") else "supplier",
                    source_type="document_facts",
                    organization_name=current.get("organization_name"),
                    published_at=row.published_at,
                    closing_at=row.closing_at,
                    amount_reference=current.get("amount_reference"),
                    amount_currency=current.get("amount_currency"),
                    amount_uyu=current.get("amount_uyu"),
                    amount_uyu_rate_date=current.get("amount_uyu_rate_date"),
                    source_url=None,
                    award_document_url=None,
                )
            )
        return items


def collect_tender_enrichment_map(session, tender_ids: list[uuid.UUID], allow_text_resolution: bool = False) -> dict[uuid.UUID, dict]:
    if not tender_ids:
        return {}
    rows = session.execute(
        select(
            Tender.id,
            Tender.published_at,
            Tender.closing_at,
            ExtractedFact.fact_name,
            ExtractedFact.fact_value,
            ExtractedFact.fact_value_text,
            ExtractedFact.fact_value_num,
            ExtractedFact.unit,
            ExtractedFact.source_snippet,
            ExtractedFact.confidence,
        )
        .join(Document, Document.tender_id == Tender.id)
        .join(ExtractedFact, ExtractedFact.document_id == Document.id)
        .where(
            Tender.id.in_(tender_ids),
            ExtractedFact.fact_name.in_(("organismo", *SUPPLIER_TAX_FACTS, *SUPPLIER_NAME_FACTS, "amount_reference")),
        )
        .order_by(Tender.id.asc(), ExtractedFact.created_at.asc())
    ).all()
    items: dict[uuid.UUID, dict] = {}
    grouped: dict[uuid.UUID, list] = defaultdict(list)
    for row in rows:
        grouped[row.id].append(row)
    for tender_id in tender_ids:
        current_rows = grouped.get(tender_id, [])
        amount_reference, amount_currency = amount_fact_for_rows(current_rows)
        reference_date = None
        for row in current_rows:
            if row.published_at or row.closing_at:
                reference_date = (row.published_at or row.closing_at).date()
                break
        amount_uyu, amount_rate_date, conversion_status, conversion_note = convert_amount(session, amount_reference, amount_currency, reference_date)
        organization_name = organization_name_for_rows(current_rows)
        suppliers = _resolve_tender_suppliers(
            session,
            tender_id=tender_id,
            current_rows=current_rows,
            organization_name=organization_name,
            allow_text_resolution=allow_text_resolution,
        )
        tcr_signals = match_tcr_signals(session, organization_name)
        items[tender_id] = {
            "organization_name": organization_name,
            "suppliers": suppliers,
            "amount_reference": amount_reference,
            "amount_currency": amount_currency,
            "amount_uyu": amount_uyu,
            "amount_uyu_rate_date": amount_rate_date,
            "amount_conversion_status": conversion_status,
            "amount_conversion_note": conversion_note,
            "tcr_signals": tcr_signals,
        }
    tax_ids = sorted({supplier["tax_id"] for payload in items.values() for supplier in payload["suppliers"] if supplier.get("tax_id")})
    history_stats = _history_stats_by_tax_id(session, tax_ids)
    for payload in items.values():
        for supplier in payload["suppliers"]:
            history = history_stats.get(supplier["tax_id"], {})
            supplier["historical_award_count"] = history.get("historical_award_count", 0)
            supplier["historical_amount_uyu"] = history.get("historical_amount_uyu")
            supplier["historical_last_activity_at"] = history.get("historical_last_activity_at")
    return items


def convert_amount(session, amount_reference: float | None, amount_currency: str | None, reference_date: date | None) -> tuple[float | None, date | None, str, str | None]:
    if amount_reference is None or amount_currency is None:
        return None, None, "missing_amount", "Sin monto o moneda estructurada."
    if amount_currency == "UYU":
        return amount_reference, reference_date, "already_uyu", None
    if amount_currency in {"UI", "UR"}:
        return None, None, "unsupported_currency", f"Moneda {amount_currency} aun no convertida."
    if reference_date is None:
        return None, None, "missing_reference_date", "No hay fecha para elegir cotizacion BCU."
    rate = session.scalar(
        select(FxRate)
        .where(FxRate.rate_date == reference_date, FxRate.currency_code == amount_currency, FxRate.rate_kind == "closing")
        .limit(1)
    )
    if rate is None:
        return None, None, "missing_fx_rate", f"Sin cotizacion BCU para {amount_currency} en {reference_date.isoformat()}."
    return round(amount_reference * rate.rate_to_uyu, 2), rate.rate_date, "converted", None


def match_tcr_signals(session, organization_name: str | None, limit: int = 5) -> list[dict]:
    normalized = normalize_name(organization_name)
    if not normalized:
        return []
    token = normalized[:24]
    rows = session.scalars(
        select(TcrResolution)
        .where(TcrResolution.organization_normalized.like(f"%{token}%"))
        .order_by(TcrResolution.resolution_date.desc().nullslast(), TcrResolution.created_at.desc())
        .limit(limit)
    ).all()
    signals = []
    for row in rows:
        signals.append(
            {
                "resolution_id": row.external_id,
                "resolution_date": row.resolution_date.isoformat() if row.resolution_date else None,
                "title": row.title,
                "organization_name": row.organization_name,
                "topic": row.topic,
                "summary": row.summary,
                "source_url": row.source_url,
                "pdf_url": row.pdf_url,
                "match_basis": "organization_name_heuristic",
            }
        )
    return signals


def get_tender_enrichment(session_manager, tender_id_or_external_id: str) -> TenderEnrichmentResponse:
    with session_manager.session() as session:
        tender = _get_tender(session, tender_id_or_external_id)
        payload = collect_tender_enrichment_map(session, [tender.id], allow_text_resolution=True).get(
            tender.id,
            {
                "organization_name": None,
                "suppliers": [],
                "amount_reference": None,
                "amount_currency": None,
                "amount_uyu": None,
                "amount_uyu_rate_date": None,
                "amount_conversion_status": "missing_amount",
                "amount_conversion_note": "Sin monto o moneda estructurada.",
                "tcr_signals": [],
            },
        )
        organization_name = payload.get("organization_name")
        evidence_documents = _document_supplier_evidence_items(session, tender.id, organization_name=organization_name)
        return TenderEnrichmentResponse(
            tender_id=tender.id,
            organization_name=payload["organization_name"],
            amount_reference=payload["amount_reference"],
            amount_currency=payload["amount_currency"],
            amount_uyu=payload["amount_uyu"],
            amount_uyu_rate_date=payload["amount_uyu_rate_date"].isoformat() if payload["amount_uyu_rate_date"] else None,
            amount_conversion_status=payload["amount_conversion_status"],
            amount_conversion_note=payload["amount_conversion_note"],
            suppliers=[TenderSupplierSummary(**item) for item in payload["suppliers"]],
            supplier_evidence_documents=[TenderSupplierEvidenceDocumentItem(**item) for item in evidence_documents],
            tcr_signals=[TenderTcrSignalItem(**item) for item in payload["tcr_signals"]],
        )


def _get_tender(session, tender_id_or_external_id: str) -> Tender:
    tender = None
    try:
        tender_uuid = uuid.UUID(tender_id_or_external_id)
    except ValueError:
        tender_uuid = None
    if tender_uuid is not None:
        tender = session.scalar(select(Tender).where(Tender.id == tender_uuid))
    if tender is None:
        tender = session.scalar(select(Tender).where(Tender.external_id == tender_id_or_external_id))
    if tender is None:
        raise LookupError("tender not found")
    return tender
