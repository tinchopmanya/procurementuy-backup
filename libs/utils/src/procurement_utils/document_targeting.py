from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


ADJUDICATION_KEYWORDS: tuple[tuple[str, str], ...] = (
    ("adjud", "nombre/titulo sugiere adjudicacion"),
    ("resol", "nombre/titulo sugiere resolucion"),
    ("fallo", "nombre/titulo sugiere fallo de adjudicacion"),
    ("acta", "nombre/titulo sugiere acta"),
    ("cuadro compar", "nombre/titulo sugiere cuadro comparativo"),
    ("comparativ", "nombre/titulo sugiere comparativo de ofertas"),
    ("oferta econ", "nombre/titulo sugiere oferta economica"),
    ("propuesta econ", "nombre/titulo sugiere propuesta economica"),
    ("empresa adjudicataria", "nombre/titulo menciona empresa adjudicataria"),
    ("proveedor adjudicatario", "nombre/titulo menciona proveedor adjudicatario"),
)
SUPPLIER_EVIDENCE_KEYWORDS: tuple[tuple[str, str], ...] = (
    ("proveedor", "nombre/titulo sugiere proveedor"),
    ("empresa", "nombre/titulo sugiere empresa"),
    ("rut", "nombre/titulo sugiere RUT"),
    ("ruc", "nombre/titulo sugiere RUC"),
    ("ofer", "nombre/titulo sugiere oferente/oferta"),
    ("propuest", "nombre/titulo sugiere propuesta"),
    ("contratista", "nombre/titulo sugiere contratista"),
)
LOW_VALUE_KEYWORDS: tuple[tuple[str, str], ...] = (
    ("pliego", "pliego/base general"),
    ("bases", "bases generales"),
    ("especificacion", "especificaciones generales"),
    ("instructivo", "instructivo/formulario general"),
    ("manual", "manual general"),
    ("formulario", "formulario generico"),
    ("declaracion jurada", "declaracion jurada generica"),
    ("constancia", "constancia administrativa"),
    ("garantia", "garantia administrativa"),
    ("cronograma", "cronograma general"),
)
TEXTUAL_EVIDENCE_FORMATS = {"doc", "docx", "xls", "xlsx", "odt", "ods", "html", "zip", "rar", "7z", "rtf", "txt", "pdf"}
TARGETING_PRIORITY_BY_LABEL = {
    "adjudication_candidate": 0,
    "supplier_evidence_candidate": 1,
    "baseline": 2,
    "low_value_document": 3,
}


@dataclass(slots=True)
class DocumentTargeting:
    adjudication_candidate: bool
    adjudication_hint: str | None
    supplier_evidence_candidate: bool
    supplier_evidence_hint: str | None
    low_value_document: bool
    low_value_reason: str | None
    targeting_reasons: list[str]
    targeting_label: str
    targeting_priority: int


@dataclass(slots=True)
class DocumentPriorityContext:
    targeting_label: str
    targeting_priority: int
    targeting_reasons: list[str]
    prioritized_entry_name: str | None
    prioritized_entry_rank: int | None


def _haystack(*values: str | None) -> str:
    return " ".join((value or "").strip().lower() for value in values if value).strip()


def classify_document_targeting(
    *,
    document_type: str | None,
    file_name: str | None,
    title: str | None = None,
    source_label: str | None = None,
    link_text: str | None = None,
    link_context: str | None = None,
    effective_format: str | None = None,
    entry_name: str | None = None,
) -> DocumentTargeting:
    haystack = _haystack(document_type, file_name, title, source_label, link_text, link_context, entry_name)
    adjudication_hint = next((hint for token, hint in ADJUDICATION_KEYWORDS if token in haystack), None)
    supplier_hint = next((hint for token, hint in SUPPLIER_EVIDENCE_KEYWORDS if token in haystack), None)
    keyword_supplier_hint = supplier_hint
    low_value_reason = next((hint for token, hint in LOW_VALUE_KEYWORDS if token in haystack), None)

    adjudication_candidate = bool(adjudication_hint) or (document_type or "").lower() in {"aclaracion_adjudicacion", "adjudicacion"}
    supplier_evidence_candidate = adjudication_candidate or bool(supplier_hint)
    if not supplier_evidence_candidate and (effective_format or "").lower() in TEXTUAL_EVIDENCE_FORMATS:
        supplier_evidence_candidate = True
        supplier_hint = "formato textual/office/archive util para capturar evidencia supplier"
    low_value_document = bool(low_value_reason) and not adjudication_candidate and not bool(keyword_supplier_hint)

    if adjudication_candidate:
        targeting_label = "adjudication_candidate"
        targeting_priority = 0
    elif supplier_evidence_candidate and not low_value_document:
        targeting_label = "supplier_evidence_candidate"
        targeting_priority = 1
    elif low_value_document:
        targeting_label = "low_value_document"
        targeting_priority = 3
    else:
        targeting_label = "baseline"
        targeting_priority = 2

    targeting_reasons: list[str] = []
    for reason in (adjudication_hint, supplier_hint, low_value_reason):
        if reason and reason not in targeting_reasons:
            targeting_reasons.append(reason)

    return DocumentTargeting(
        adjudication_candidate=adjudication_candidate,
        adjudication_hint=adjudication_hint,
        supplier_evidence_candidate=supplier_evidence_candidate,
        supplier_evidence_hint=supplier_hint,
        low_value_document=low_value_document,
        low_value_reason=low_value_reason,
        targeting_reasons=targeting_reasons,
        targeting_label=targeting_label,
        targeting_priority=targeting_priority,
    )


def archive_entry_priority_key(name: str) -> tuple[int, str]:
    targeting = classify_document_targeting(document_type=None, file_name=name, entry_name=name)
    return (targeting.targeting_priority, name.lower())


def document_priority_context(
    *,
    document_type: str | None,
    file_name: str | None,
    title: str | None = None,
    metadata_json: dict | None = None,
) -> DocumentPriorityContext:
    metadata = metadata_json or {}
    document_targeting = classify_document_targeting(
        document_type=document_type,
        file_name=file_name,
        title=title,
        source_label=metadata.get("source_label"),
        link_text=metadata.get("source_link_text"),
        link_context=metadata.get("source_link_context"),
    )
    effective_priority = document_targeting.targeting_priority
    effective_label = document_targeting.targeting_label
    effective_reasons = list(document_targeting.targeting_reasons)
    prioritized_entry_name = None
    prioritized_entry_rank = None

    summaries = metadata.get("archive_entry_summaries") or []
    for summary in summaries:
        entry_label = str(summary.get("targeting_bucket") or "baseline")
        entry_priority = TARGETING_PRIORITY_BY_LABEL.get(entry_label, 2)
        entry_rank = summary.get("entry_rank")
        entry_name = summary.get("entry_name")
        should_promote = (
            entry_priority < effective_priority
            or (
                entry_priority == effective_priority
                and prioritized_entry_name is None
                and entry_name is not None
            )
        )
        if not should_promote:
            continue
        effective_priority = entry_priority
        effective_label = entry_label
        prioritized_entry_name = entry_name
        prioritized_entry_rank = entry_rank if isinstance(entry_rank, int) else None
        effective_reasons = []
        for reason in summary.get("targeting_reasons") or []:
            if reason and reason not in effective_reasons:
                effective_reasons.append(str(reason))

    return DocumentPriorityContext(
        targeting_label=effective_label,
        targeting_priority=effective_priority,
        targeting_reasons=effective_reasons,
        prioritized_entry_name=prioritized_entry_name,
        prioritized_entry_rank=prioritized_entry_rank,
    )


def document_priority_sort_key(
    *,
    document_type: str | None,
    file_name: str | None,
    title: str | None = None,
    metadata_json: dict | None = None,
    downloaded_at: datetime | None = None,
    created_at: datetime | None = None,
) -> tuple[int, int, float, float, str]:
    context = document_priority_context(
        document_type=document_type,
        file_name=file_name,
        title=title,
        metadata_json=metadata_json,
    )
    downloaded_ts = downloaded_at.timestamp() if downloaded_at is not None else float("-inf")
    created_ts = created_at.timestamp() if created_at is not None else float("-inf")
    return (
        context.targeting_priority,
        context.prioritized_entry_rank if context.prioritized_entry_rank is not None else 9999,
        -downloaded_ts,
        -created_ts,
        (file_name or "").lower(),
    )
