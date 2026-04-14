from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import unicodedata


REAL_ADJUDICATION_KEYWORDS: tuple[tuple[str, str], ...] = (
    ("adjudic", "nombre/titulo sugiere adjudicacion real"),
    ("fallo de adjudic", "nombre/titulo sugiere fallo de adjudicacion"),
    ("fallo adjudic", "nombre/titulo sugiere fallo de adjudicacion"),
    ("acta adjudic", "nombre/titulo sugiere acta de adjudicacion"),
    ("cuadro compar", "nombre/titulo sugiere cuadro comparativo"),
    ("comparativ", "nombre/titulo sugiere comparativo de ofertas"),
    ("oferta econ", "nombre/titulo sugiere oferta economica"),
    ("propuesta econ", "nombre/titulo sugiere propuesta economica"),
    ("empresa adjudicataria", "nombre/titulo menciona empresa adjudicataria"),
    ("proveedor adjudicatario", "nombre/titulo menciona proveedor adjudicatario"),
    ("se adjudica a", "texto sugiere adjudicacion directa"),
    ("adjudicase", "texto sugiere adjudicacion directa"),
)
GENERIC_RESOLUTION_KEYWORDS: tuple[tuple[str, str], ...] = (
    ("resolucion", "nombre/titulo sugiere resolucion"),
    ("resol", "nombre/titulo sugiere resolucion"),
    ("acta", "nombre/titulo sugiere acta"),
    ("fallo", "nombre/titulo sugiere fallo"),
)
EXTENSION_MODIFICATION_KEYWORDS: tuple[tuple[str, str], ...] = (
    ("prorroga", "nombre/titulo sugiere prorroga"),
    ("ampliacion", "nombre/titulo sugiere ampliacion"),
    ("modificacion", "nombre/titulo sugiere modificacion"),
    ("complementaria", "nombre/titulo sugiere resolucion complementaria"),
    ("complementario", "nombre/titulo sugiere resolucion complementaria"),
)
APPROVAL_KEYWORDS: tuple[tuple[str, str], ...] = (
    ("aprobacion de llamado", "nombre/titulo sugiere aprobacion de llamado"),
    ("aprobacion del llamado", "nombre/titulo sugiere aprobacion de llamado"),
    ("aprobacion de pliego", "nombre/titulo sugiere aprobacion de pliego"),
    ("aprobacion del pliego", "nombre/titulo sugiere aprobacion de pliego"),
    ("aprueba llamado", "nombre/titulo sugiere aprobacion de llamado"),
    ("aprueba pliego", "nombre/titulo sugiere aprobacion de pliego"),
)
CLARIFICATION_KEYWORDS: tuple[tuple[str, str], ...] = (
    ("circular", "nombre/titulo sugiere circular"),
    ("aclaracion", "nombre/titulo sugiere aclaracion"),
    ("enmienda", "nombre/titulo sugiere enmienda"),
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
    resolution_classification: str | None
    resolution_reason: str | None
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
    resolution_classification: str | None
    resolution_reason: str | None
    prioritized_entry_name: str | None
    prioritized_entry_rank: int | None


def _normalize_text(value: str | None) -> str:
    normalized = unicodedata.normalize("NFKD", value or "")
    return "".join(ch for ch in normalized if not unicodedata.combining(ch)).strip().lower()


def _haystack(*values: str | None) -> str:
    return " ".join(_normalize_text(value) for value in values if value).strip()


def _priority_for_targeting(*, targeting_label: str, resolution_classification: str | None) -> int:
    if targeting_label == "adjudication_candidate":
        return 0
    if targeting_label == "supplier_evidence_candidate":
        return {
            "resolution_generic": 2,
            "aclaracion_o_circular": 3,
            "aprobacion_pliego_o_llamado": 4,
            "prorroga_ampliacion_modificacion": 5,
            "generic_formulario": 6,
        }.get(resolution_classification or "baseline", 1)
    if targeting_label == "low_value_document":
        return 6
    return {
        "resolution_generic": 2,
        "aclaracion_o_circular": 4,
        "aprobacion_pliego_o_llamado": 5,
        "prorroga_ampliacion_modificacion": 5,
        "generic_formulario": 6,
    }.get(resolution_classification or "baseline", 3)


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
    extension_reason = next((hint for token, hint in EXTENSION_MODIFICATION_KEYWORDS if token in haystack), None)
    approval_reason = next((hint for token, hint in APPROVAL_KEYWORDS if token in haystack), None)
    clarification_reason = next((hint for token, hint in CLARIFICATION_KEYWORDS if token in haystack), None)
    adjudication_hint = next((hint for token, hint in REAL_ADJUDICATION_KEYWORDS if token in haystack), None)
    generic_resolution_reason = next((hint for token, hint in GENERIC_RESOLUTION_KEYWORDS if token in haystack), None)
    supplier_hint = next((hint for token, hint in SUPPLIER_EVIDENCE_KEYWORDS if token in haystack), None)
    keyword_supplier_hint = supplier_hint
    low_value_reason = next((hint for token, hint in LOW_VALUE_KEYWORDS if token in haystack), None)

    resolution_classification = None
    resolution_reason = None
    if extension_reason:
        resolution_classification = "prorroga_ampliacion_modificacion"
        resolution_reason = extension_reason
    elif approval_reason:
        resolution_classification = "aprobacion_pliego_o_llamado"
        resolution_reason = approval_reason
    elif adjudication_hint or (document_type or "").lower() == "adjudicacion":
        resolution_classification = "real_adjudication"
        resolution_reason = adjudication_hint or "document_type sugiere adjudicacion real"
    elif clarification_reason or (document_type or "").lower() in {"aclaracion_llamado", "aclaracion_adjudicacion"}:
        resolution_classification = "aclaracion_o_circular"
        resolution_reason = clarification_reason or "document_type sugiere aclaracion/circular"
    elif generic_resolution_reason:
        resolution_classification = "resolution_generic"
        resolution_reason = generic_resolution_reason
    elif low_value_reason:
        resolution_classification = "generic_formulario"
        resolution_reason = low_value_reason

    adjudication_candidate = resolution_classification == "real_adjudication"
    supplier_evidence_candidate = adjudication_candidate or bool(supplier_hint)
    if not supplier_evidence_candidate and (effective_format or "").lower() in TEXTUAL_EVIDENCE_FORMATS:
        supplier_evidence_candidate = True
        supplier_hint = "formato textual/office/archive util para capturar evidencia supplier"
    low_value_document = resolution_classification == "generic_formulario" and not adjudication_candidate and not bool(keyword_supplier_hint)

    if adjudication_candidate:
        targeting_label = "adjudication_candidate"
    elif supplier_evidence_candidate and not low_value_document:
        targeting_label = "supplier_evidence_candidate"
    elif low_value_document:
        targeting_label = "low_value_document"
    else:
        targeting_label = "baseline"

    targeting_priority = _priority_for_targeting(
        targeting_label=targeting_label,
        resolution_classification=resolution_classification,
    )

    targeting_reasons: list[str] = []
    for reason in (resolution_reason, adjudication_hint, supplier_hint, low_value_reason):
        if reason and reason not in targeting_reasons:
            targeting_reasons.append(reason)

    return DocumentTargeting(
        adjudication_candidate=adjudication_candidate,
        adjudication_hint=adjudication_hint,
        resolution_classification=resolution_classification,
        resolution_reason=resolution_reason,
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
    effective_resolution_classification = document_targeting.resolution_classification
    effective_resolution_reason = document_targeting.resolution_reason
    prioritized_entry_name = None
    prioritized_entry_rank = None

    summaries = metadata.get("archive_entry_summaries") or []
    for summary in summaries:
        entry_label = str(summary.get("targeting_bucket") or "baseline")
        entry_resolution_classification = summary.get("resolution_classification")
        entry_priority = _priority_for_targeting(
            targeting_label=entry_label,
            resolution_classification=entry_resolution_classification,
        )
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
        effective_resolution_classification = entry_resolution_classification
        effective_resolution_reason = summary.get("resolution_reason")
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
        resolution_classification=effective_resolution_classification,
        resolution_reason=effective_resolution_reason,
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
