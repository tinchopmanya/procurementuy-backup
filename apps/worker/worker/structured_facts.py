from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select

from procurement_db.models import Document, DocumentPageText, ExtractedFact, ExtractionRun
from procurement_utils.document_targeting import document_priority_sort_key


STRUCTURED_FACT_EXTRACTOR_NAME = "deterministic_rules_v1"
SUPPLIER_NAME_STOP_MARKERS = (
    " rut ",
    " ruc ",
    " c.i.",
    " ci ",
    " cédula ",
    " cedula ",
    " en concepto ",
    " de pagos ",
    " de pago ",
    " forma de pago ",
    " condiciones de pago ",
    " debera ",
    " deberá ",
    " deberan ",
    " deberán ",
    " podra ",
    " podrá ",
    " sera ",
    " será ",
    " cuya ",
    " que ",
    " para ",
    " originad",
    " cumplimiento ",
    " conformidad ",
    " trabajos adjudicados",
    " solicitud",
    " personal asignado",
)
GENERIC_SUPPLIER_NAME_PATTERNS = (
    r"\bCUYA OFERTA HAYA SIDO ADJUDICADA\b",
    r"\bEMPRESA ADJUDICATARIA EN CONCEPTO\b",
    r"\bPROVEEDOR ADJUDICATARIO EN CONCEPTO\b",
    r"\bCONFORMIDAD DE DICHO PERSONAL\b",
    r"\bTRABAJOS ADJUDICADOS\b",
    r"\bAPLICACION DE LA PREFERENCIA\b",
    r"\bEN CUMPLIMIENTO DE\b",
    r"\bFORMA DE PAGO\b",
    r"\bCONDICIONES DE PAGO\b",
    r"\bATENCION A PROVEEDORES\b",
)
GENERIC_SUPPLIER_NAME_TOKENS = {
    "PROVEEDOR",
    "ADJUDICATARIO",
    "CONTRATISTA",
    "CONTRATISTA GENERAL",
    "OFERENTE",
    "PROPONENTE",
    "EMPRESA ADJUDICATARIA",
    "EMPRESA PROVEEDORA",
    "RAZON SOCIAL",
    "RAZON SOCIAL DEL PROVEEDOR",
}
COMPANY_SUFFIX_TOKENS = {
    "SA",
    "S.A",
    "SAS",
    "SRL",
    "S.R.L",
    "LTDA",
    "LIMITADA",
    "SUCURSAL",
    "SOCIEDAD ANONIMA",
    "SOCIEDAD DE RESPONSABILIDAD LIMITADA",
}
SUPPLIER_NAME_CONNECTOR_TOKENS = {"DE", "DEL", "LA", "LAS", "LOS", "Y", "E"}
AWARD_CONTEXT_PATTERNS = (
    re.compile(r"(?i)\b(resoluci[oó]n\s+de\s+adjudicaci[oó]n|acto\s+de\s+adjudicaci[oó]n|se\s+adjudica\s+a|adjud[ií]case|oferente\s+adjudicado)\b"),
    re.compile(r"(?i)\b(proveedor\s+adjudicatario|empresa\s+adjudicataria|firma\s+adjudicataria|contratista)\b"),
    re.compile(r"(?i)\b(adjudicatario|adjudicataria)\b.*\b(rut|ruc|raz[oó]n\s+social|empresa|proveedor)\b"),
)


@dataclass(slots=True)
class CandidateFact:
    fact_name: str
    fact_value: str
    fact_value_text: str | None
    fact_value_num: float | None
    unit: str | None
    source_snippet: str
    page_from: int
    page_to: int
    confidence: float
    extractor_name: str = STRUCTURED_FACT_EXTRACTOR_NAME


@dataclass(slots=True)
class StructuredExtractionResult:
    extraction_run_id: str
    documents_seen: int
    facts_written: int


@dataclass(slots=True)
class NormalizedValue:
    fact_value: str
    fact_value_text: str | None = None
    fact_value_num: float | None = None
    unit: str | None = None


def normalize_spaces(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def build_snippet(text: str, start: int, end: int, window: int = 100) -> str:
    if not normalize_spaces(text):
        return ""
    left = max(0, start - window)
    right = min(len(text), end + window)
    return normalize_spaces(text[left:right])


def parse_datetime_to_iso(raw_value: str) -> str | None:
    cleaned = normalize_spaces(raw_value)
    for fmt in ("%d/%m/%Y %H:%M", "%d/%m/%Y %H.%M", "%d/%m/%Y"):
        try:
            return datetime.strptime(cleaned, fmt).replace(tzinfo=UTC).isoformat()
        except ValueError:
            continue
    return None


def parse_decimal(raw_value: str) -> float | None:
    cleaned = normalize_spaces(raw_value).lower().replace(" ", "")
    if not cleaned:
        return None
    if "," in cleaned and "." in cleaned:
        cleaned = cleaned.replace(".", "").replace(",", ".")
    else:
        cleaned = cleaned.replace(",", ".")
    try:
        return float(cleaned)
    except ValueError:
        return None


def normalize_percentage(raw_value: str) -> NormalizedValue | None:
    match = re.search(r"(?P<num>\d+(?:[.,]\d+)?)\s*%", raw_value)
    if not match:
        return None
    value_num = parse_decimal(match.group("num"))
    if value_num is None:
        return None
    return NormalizedValue(
        fact_value=f"{match.group('num').replace(',', '.')}%",
        fact_value_text=normalize_spaces(raw_value).lower(),
        fact_value_num=value_num,
        unit="pct",
    )


def normalize_currency_or_percentage(raw_value: str) -> NormalizedValue | None:
    percentage = normalize_percentage(raw_value)
    if percentage is not None:
        return percentage

    match = re.search(r"(?P<unit>\$|ui|ur)\s*(?P<num>\d[\d\.\,]*)", raw_value, flags=re.IGNORECASE)
    if not match:
        return None
    value_num = parse_decimal(match.group("num"))
    if value_num is None:
        return None
    unit_map = {"$": "uyu", "ui": "ui", "ur": "ur"}
    unit_raw = match.group("unit").lower()
    return NormalizedValue(
        fact_value=normalize_spaces(raw_value).lower(),
        fact_value_text=normalize_spaces(raw_value).lower(),
        fact_value_num=value_num,
        unit=unit_map[unit_raw],
    )


def normalize_tax_id(raw_value: str) -> NormalizedValue | None:
    digits = re.sub(r"\D+", "", raw_value)
    if len(digits) < 8:
        return None
    return NormalizedValue(fact_value=digits, fact_value_text=digits)


def normalize_money_amount(raw_value: str) -> NormalizedValue | None:
    cleaned = normalize_spaces(raw_value)
    match = re.search(
        r"(?P<currency>usd|u\$s|us\$|d[oó]lares|eur|euro|euros|\$|ui|ur)\s*(?P<num>\d[\d\.\,]*)",
        cleaned,
        flags=re.IGNORECASE,
    )
    if not match:
        return None
    value_num = parse_decimal(match.group("num"))
    if value_num is None:
        return None
    currency_raw = match.group("currency").lower()
    unit_map = {
        "$": "uyu",
        "usd": "usd",
        "u$s": "usd",
        "us$": "usd",
        "dolares": "usd",
        "dólares": "usd",
        "eur": "eur",
        "euro": "eur",
        "euros": "eur",
        "ui": "ui",
        "ur": "ur",
    }
    return NormalizedValue(
        fact_value=cleaned,
        fact_value_text=cleaned,
        fact_value_num=value_num,
        unit=unit_map[currency_raw],
    )


def normalize_duration(raw_value: str) -> NormalizedValue | None:
    cleaned = normalize_spaces(raw_value).lower()
    match = re.search(r"(?P<num>\d+(?:[.,]\d+)?)\s+(?P<unit>d[ií]as?|mes(?:es)?|a[nñ]o(?:s)?)\s*(?P<qualifier>corridos|h[aá]biles)?", cleaned)
    if not match:
        return None
    value_num = parse_decimal(match.group("num"))
    if value_num is None:
        return None
    unit_token = match.group("unit")
    qualifier = match.group("qualifier")
    if unit_token.startswith("d"):
        unit = "dias"
    elif unit_token.startswith("mes"):
        unit = "meses"
    else:
        unit = "anios"
    if qualifier:
        qualifier = qualifier.replace("á", "a").replace("í", "i")
        unit = f"{unit}_{qualifier}"
    return NormalizedValue(
        fact_value=cleaned,
        fact_value_text=cleaned,
        fact_value_num=value_num,
        unit=unit,
    )


def normalize_points_or_percentage(raw_value: str) -> NormalizedValue | None:
    percentage = normalize_percentage(raw_value)
    if percentage is not None:
        return percentage
    cleaned = normalize_spaces(raw_value).lower()
    match = re.search(r"(?P<num>\d+(?:[.,]\d+)?)\s+puntos", cleaned)
    if not match:
        return None
    value_num = parse_decimal(match.group("num"))
    if value_num is None:
        return None
    return NormalizedValue(
        fact_value=cleaned,
        fact_value_text=cleaned,
        fact_value_num=value_num,
        unit="puntos",
    )


def normalize_plain_text(raw_value: str) -> NormalizedValue:
    cleaned = normalize_spaces(raw_value)
    return NormalizedValue(fact_value=cleaned, fact_value_text=cleaned)


def normalize_lower_text(raw_value: str) -> NormalizedValue:
    cleaned = normalize_spaces(raw_value).lower()
    return NormalizedValue(fact_value=cleaned, fact_value_text=cleaned)


def normalize_datetime_value(raw_value: str) -> NormalizedValue | None:
    parsed = parse_datetime_to_iso(raw_value)
    if parsed is None:
        return None
    return NormalizedValue(fact_value=parsed, fact_value_text=normalize_spaces(raw_value))


def _trim_supplier_name_candidate(raw_value: str) -> str:
    cleaned = normalize_spaces(raw_value).strip(" .,:;-")
    cleaned = re.sub(
        r"(?i)^(?:la|el)\s+(?:empresa|firma|raz[oó]n social|oferente|proveedor|adjudicatari[oa])\s+",
        "",
        cleaned,
    )
    lowered = f" {cleaned.lower()} "
    cut_at: int | None = None
    for marker in SUPPLIER_NAME_STOP_MARKERS:
        idx = lowered.find(marker)
        if idx >= 0:
            cut_at = idx if cut_at is None else min(cut_at, idx)
    if cut_at is not None:
        cleaned = cleaned[:cut_at].strip(" .,:;-")
    return cleaned


def _looks_generic_supplier_name_value(value: str) -> bool:
    normalized = normalize_spaces(value).upper()
    if not normalized:
        return True
    if normalized in GENERIC_SUPPLIER_NAME_TOKENS:
        return True
    if any(re.search(pattern, normalized) for pattern in GENERIC_SUPPLIER_NAME_PATTERNS):
        return True
    if re.search(
        r"\b(DEBERA|DEBERÁ|DEBERAN|DEBERÁN|PODRA|PODRÁ|SERA|SERÁ|CONCEPTO|PAGO|FACTUR|TRABAJ|SOLICITUD|PERSONAL|CUMPLIMIENTO|CONFORMIDAD|PREFERENCIA)\b",
        normalized,
    ):
        return True
    words = [token for token in re.findall(r"[A-ZÁÉÍÓÚÑ0-9.&/-]+", normalized) if any(ch.isalpha() for ch in token)]
    if len(words) < 2:
        return True
    if len(words) > 8 and not any(suffix in normalized for suffix in COMPANY_SUFFIX_TOKENS):
        return True
    return False


def _looks_name_like_casing(value: str) -> bool:
    tokens = [token.strip(".,;:-") for token in normalize_spaces(value).split() if token.strip(".,;:-")]
    alpha_tokens = [token for token in tokens if any(ch.isalpha() for ch in token)]
    if len(alpha_tokens) < 2:
        return False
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
    return valid >= max(2, len(alpha_tokens) - 1)


def normalize_supplier_name_strong(raw_value: str) -> NormalizedValue | None:
    cleaned = _trim_supplier_name_candidate(raw_value)
    if not cleaned:
        return None
    if len(cleaned) < 4 or len(cleaned) > 120:
        return None
    if _looks_generic_supplier_name_value(cleaned):
        return None
    if not _looks_name_like_casing(cleaned) and not any(suffix in cleaned.upper() for suffix in COMPANY_SUFFIX_TOKENS):
        return None
    return NormalizedValue(fact_value=cleaned, fact_value_text=cleaned)


def first_match_fact(
    page_number: int,
    page_text: str,
    fact_name: str,
    patterns: list[tuple[str, float]],
    normalizer,
) -> CandidateFact | None:
    for pattern, confidence in patterns:
        match = re.search(pattern, page_text, flags=re.IGNORECASE)
        if not match:
            continue
        raw_value = match.group("value").strip()
        normalized = normalizer(raw_value)
        if normalized is None or not normalized.fact_value:
            continue
        return CandidateFact(
            fact_name=fact_name,
            fact_value=normalized.fact_value,
            fact_value_text=normalized.fact_value_text,
            fact_value_num=normalized.fact_value_num,
            unit=normalized.unit,
            source_snippet=build_snippet(page_text, match.start(), match.end()),
            page_from=page_number,
            page_to=page_number,
            confidence=confidence,
        )
    return None


def _line_has_award_context(line: str) -> bool:
    normalized = normalize_spaces(line)
    if not normalized:
        return False
    return any(pattern.search(normalized) for pattern in AWARD_CONTEXT_PATTERNS)


def _table_like_delimiter_present(line: str) -> bool:
    return any(token in line for token in ("|", ";", "\t")) or bool(re.search(r"\s{2,}", line))


def _extract_award_pair_facts_from_lines(page_number: int, page_text: str) -> list[CandidateFact]:
    raw_lines = [normalize_spaces(part) for part in re.split(r"[\r\n]+", page_text) if normalize_spaces(part)]
    if not raw_lines:
        return []
    facts: list[CandidateFact] = []
    header_present = any(
        ("rut" in line.lower() or "ruc" in line.lower())
        and (
            "razon social" in line.lower()
            or "razón social" in line.lower()
            or "empresa" in line.lower()
            or "proveedor" in line.lower()
            or "adjudicatario" in line.lower()
        )
        for line in raw_lines
    )
    pair_patterns = (
        re.compile(
            r"(?i)(?P<name>[A-ZÁÉÍÓÚÑ0-9][A-ZÁÉÍÓÚÑ0-9 .,&/\-]{2,120}?)(?:\s{2,}|\s*\|\s*|\s*;\s*|\s+)(?:RUT|RUC)\s*[:\-]?\s*(?P<tax>\d[\d\.\-]{7,20})"
        ),
        re.compile(
            r"(?i)(?P<name>[A-ZÁÉÍÓÚÑ0-9][A-ZÁÉÍÓÚÑ0-9 .,&/\-]{2,120}?)\s+(?:RUT|RUC)\s*[:\-]?\s*(?P<tax>\d[\d\.\-]{7,20})"
        ),
        re.compile(
            r"(?i)(?:RUT|RUC)\s*[:\-]?\s*(?P<tax>\d[\d\.\-]{7,20})(?:\s{2,}|\s*\|\s*|\s*;\s*|\s+)(?P<name>[A-ZÁÉÍÓÚÑ0-9][A-ZÁÉÍÓÚÑ0-9 .,&/\-]{2,120})"
        ),
    )
    header_pair_patterns = (
        re.compile(
            r"(?i)(?P<name>[A-ZÁÉÍÓÚÑ0-9][A-ZÁÉÍÓÚÑ0-9 .,&/\-]{2,120}?)(?:\s{2,}|\s*\|\s*|\s*;\s*|\t+)(?P<tax>\d[\d\.\-]{7,20})"
        ),
        re.compile(
            r"(?i)(?P<tax>\d[\d\.\-]{7,20})(?:\s{2,}|\s*\|\s*|\s*;\s*|\t+)(?P<name>[A-ZÁÉÍÓÚÑ0-9][A-ZÁÉÍÓÚÑ0-9 .,&/\-]{2,120})"
        ),
    )
    for index, line in enumerate(raw_lines):
        context_lines = raw_lines[max(0, index - 1) : min(len(raw_lines), index + 2)]
        context_text = " ".join(context_lines)
        context_strong = _line_has_award_context(context_text) or (header_present and _table_like_delimiter_present(line))
        if not context_strong:
            continue
        active_patterns = pair_patterns + (header_pair_patterns if header_present else ())
        for pattern in active_patterns:
            match = pattern.search(line)
            if not match:
                continue
            normalized_tax = normalize_tax_id(match.group("tax"))
            normalized_name = normalize_supplier_name_strong(match.group("name"))
            if normalized_tax is None or normalized_name is None:
                continue
            snippet = normalize_spaces(context_text)
            facts.append(
                CandidateFact(
                    fact_name="award_supplier_tax_id",
                    fact_value=normalized_tax.fact_value,
                    fact_value_text=normalized_tax.fact_value_text,
                    fact_value_num=None,
                    unit=None,
                    source_snippet=snippet,
                    page_from=page_number,
                    page_to=page_number,
                    confidence=0.995,
                )
            )
            facts.append(
                CandidateFact(
                    fact_name="award_supplier_name",
                    fact_value=normalized_name.fact_value,
                    fact_value_text=normalized_name.fact_value_text,
                    fact_value_num=None,
                    unit=None,
                    source_snippet=snippet,
                    page_from=page_number,
                    page_to=page_number,
                    confidence=0.995,
                )
            )
            break
    return facts


def choose_better_fact(current: CandidateFact | None, candidate: CandidateFact) -> CandidateFact:
    if current is None:
        return candidate
    current_key = (-current.confidence, current.page_from, len(current.source_snippet))
    candidate_key = (-candidate.confidence, candidate.page_from, len(candidate.source_snippet))
    return candidate if candidate_key < current_key else current


def extract_facts_from_page(page_number: int, page_text: str) -> list[CandidateFact]:
    facts: list[CandidateFact] = []

    definitions = [
        (
            "nro_licitacion",
            [
                (r"(?:nro\.?|numero|n[uú]mero)\s+de\s+(?:licitaci[oó]n|compra)\s*[:\-]?\s*(?P<value>[A-Z]?\d+(?:/\d{4})?)", 0.98),
                (r"(?:licitaci[oó]n\s+(?:p[úu]blica|abreviada)|compra directa|concurso de precios)\s+(?:nro\.?|n[uú]mero|numero)\s*[:\-]?\s*(?P<value>[A-Z]?\d+(?:/\d{4})?)", 0.97),
            ],
            normalize_plain_text,
        ),
        (
            "organismo",
            [
                (r"(?:organismo|inciso|unidad ejecutora|comprador|convoca)\s*[:\-]\s*(?P<value>[A-ZÁÉÍÓÚÑ][^\n\r:]{3,120})", 0.98),
            ],
            normalize_plain_text,
        ),
        (
            "opening_at",
            [
                (r"(?:fecha\s+y\s+hora\s+de\s+apertura|apertura(?:\s+de\s+ofertas)?)\s*[:\-]?\s*(?P<value>\d{1,2}/\d{1,2}/\d{4}(?:\s+\d{1,2}[:.]\d{2})?)", 0.99),
            ],
            normalize_datetime_value,
        ),
        (
            "closing_at",
            [
                (r"(?:fecha\s+l[ií]mite|fecha\s+limite|recepci[oó]n\s+de\s+ofertas\s+hasta|cierre\s+de\s+ofertas|tope\s+de\s+recepci[oó]n)\s*[:\-]?\s*(?P<value>\d{1,2}/\d{1,2}/\d{4}(?:\s+\d{1,2}[:.]\d{2})?)", 0.99),
            ],
            normalize_datetime_value,
        ),
        (
            "procurement_method",
            [
                (r"(?:procedimiento|tipo\s+de\s+compra|modalidad)\s*[:\-]?\s*(?P<value>licitaci[oó]n p[úu]blica|licitaci[oó]n abreviada|compra directa|concurso de precios|compra por excepci[oó]n)", 0.97),
                (r"\b(?P<value>licitaci[oó]n p[úu]blica|licitaci[oó]n abreviada|compra directa|concurso de precios|compra por excepci[oó]n)\b", 0.9),
            ],
            normalize_lower_text,
        ),
        (
            "criterio_precio",
            [
                (r"(?:criterio\s+de\s+adjudicaci[oó]n|criterio\s+precio|precio)\s*[:\-]?\s*(?P<value>menor precio|precio m[aá]s bajo|solo precio)", 0.97),
            ],
            normalize_lower_text,
        ),
        (
            "award_supplier_tax_id",
            [
                (r"(?:resoluci[oÃ³]n\s+de\s+adjudicaci[oÃ³]n|acto\s+de\s+adjudicaci[oÃ³]n|adjud[iÃ­]case|se\s+adjudica\s+a|proveedor\s+adjudicatario|empresa\s+adjudicataria|firma\s+adjudicataria)\D{0,120}(?:rut|ruc)\s*[:\-]?\s*(?P<value>\d[\d\.\-]{7,20})", 0.97),
                (r"(?:rut|ruc)\s*[:\-]?\s*(?P<value>\d[\d\.\-]{7,20})\D{0,120}(?:adjudicatari[oa]|empresa\s+adjudicataria|proveedor\s+adjudicatario|se\s+adjudica\s+a)", 0.96),
            ],
            normalize_tax_id,
        ),
        (
            "award_supplier_name",
            [
                (r"(?:se\s+adjudica\s+a|adjud[iÃ­]case\s+a|proveedor\s+adjudicatario|empresa\s+adjudicataria|firma\s+adjudicataria|oferente\s+adjudicado)\s*[:\-]?\s*(?P<value>[A-ZÃÃ‰ÃÃ“ÃšÃ‘0-9][^\n\r:]{3,160})", 0.95),
                (r"(?:resoluci[oÃ³]n\s+de\s+adjudicaci[oÃ³]n|acto\s+de\s+adjudicaci[oÃ³]n)\D{0,120}(?:a\s+favor\s+de|a\s+la\s+empresa|al\s+oferente)\s*(?P<value>[A-ZÃÃ‰ÃÃ“ÃšÃ‘0-9][^\n\r:]{3,160})", 0.94),
            ],
            normalize_supplier_name_strong,
        ),
        (
            "supplier_tax_id",
            [
                (r"(?:rut|ruc)\s*(?:del\s+proveedor|del\s+adjudicatario|proveedor|adjudicatario)?\s*[:\-]?\s*(?P<value>\d[\d\.\-]{7,20})", 0.92),
                (r"(?:rut|ruc)\s*(?:del\s+oferente|del\s+contratista|de\s+la\s+empresa\s+adjudicataria|de\s+la\s+raz[oó]n\s+social)\s*[:\-]?\s*(?P<value>\d[\d\.\-]{7,20})", 0.91),
                (r"(?:proveedor\s+adjudicatario|empresa\s+adjudicataria|oferente|contratista(?:\s+general)?)\D{0,40}(?:rut|ruc)\s*[:\-]?\s*(?P<value>\d[\d\.\-]{7,20})", 0.9),
            ],
            normalize_tax_id,
        ),
        (
            "supplier_name",
            [
                (r"(?:proveedor|adjudicatario|raz[oó]n\s+social)\s*[:\-]\s*(?P<value>[A-ZÁÉÍÓÚÑ0-9][^\n\r:]{3,160})", 0.88),
                (r"(?:proveedor\s+adjudicatario|empresa\s+adjudicataria|oferente|contratista(?:\s+general)?|raz[oó]n\s+social\s+del\s+proveedor)\s*[:\-]\s*(?P<value>[A-ZÁÉÍÓÚÑ0-9][^\n\r:]{3,160})", 0.87),
            ],
            normalize_supplier_name_strong,
        ),
        (
            "amount_reference",
            [
                (r"(?:monto\s+estimado|presupuesto\s+estimado|monto\s+total|precio\s+total|importe)\s*[:\-]?\s*(?P<value>(?:usd|u\$s|us\$|d[oó]lares|eur|euro|euros|\$|ui|ur)\s*\d[\d\.\,]*)", 0.9),
            ],
            normalize_money_amount,
        ),
        (
            "garantia_mantenimiento_oferta",
            [
                (r"(?:garant[ií]a\s+de\s+mantenimiento\s+de\s+oferta|mantenimiento\s+de\s+oferta)\s*[:\-]?\s*(?P<value>\d+(?:[.,]\d+)?\s*%|\$\s*\d[\d\.\,]*|ui\s*\d[\d\.\,]*|ur\s*\d[\d\.\,]*)", 0.98),
            ],
            normalize_currency_or_percentage,
        ),
        (
            "garantia_cumplimiento",
            [
                (r"(?:garant[ií]a\s+de\s+cumplimiento(?:\s+de\s+contrato)?|cumplimiento\s+de\s+contrato)\s*[:\-]?\s*(?P<value>\d+(?:[.,]\d+)?\s*%|\$\s*\d[\d\.\,]*|ui\s*\d[\d\.\,]*|ur\s*\d[\d\.\,]*)", 0.98),
            ],
            normalize_currency_or_percentage,
        ),
        (
            "multa_diaria_pct",
            [
                (r"(?:multa\s+diaria|penalidad\s+diaria)\s*[:\-]?\s*(?P<value>\d+(?:[.,]\d+)?\s*%)", 0.97),
            ],
            normalize_percentage,
        ),
        (
            "plazo_entrega",
            [
                (r"(?:plazo\s+de\s+entrega|entrega\s+en)\s*[:\-]?\s*(?P<value>\d+\s+(?:d[ií]as?\s+(?:corridos|h[aá]biles)|mes(?:es)?|a[nñ]os?))", 0.96),
            ],
            normalize_duration,
        ),
        (
            "vigencia_contrato",
            [
                (r"(?:vigencia\s+del\s+contrato|plazo\s+de\s+vigencia(?:\s+del\s+contrato)?)\s*[:\-]?\s*(?P<value>\d+\s+(?:mes(?:es)?|a[nñ]os?|d[ií]as?\s+(?:corridos|h[aá]biles)))", 0.96),
            ],
            normalize_duration,
        ),
        (
            "criterio_tecnico",
            [
                (r"(?:criterio\s+t[eé]cnico|ponderaci[oó]n\s+t[eé]cnica|evaluaci[oó]n\s+t[eé]cnica)\s*[:\-]?\s*(?P<value>\d+(?:[.,]\d+)?\s*(?:puntos|%))", 0.95),
            ],
            normalize_points_or_percentage,
        ),
        (
            "criterio_antecedentes",
            [
                (r"(?:criterio\s+de\s+antecedentes|criterio\s+antecedentes|antecedentes\s+a\s+evaluar)\s*[:\-]?\s*(?P<value>\d+(?:[.,]\d+)?\s*(?:puntos|%))", 0.95),
            ],
            normalize_points_or_percentage,
        ),
        (
            "criterio_plazo",
            [
                (r"(?:criterio\s+plazo|plazo\s+de\s+entrega\s+a\s+evaluar)\s*[:\-]?\s*(?P<value>\d+(?:[.,]\d+)?\s*(?:puntos|%))", 0.94),
            ],
            normalize_points_or_percentage,
        ),
        (
            "fecha_limite_consultas",
            [
                (r"(?:fecha\s+l[ií]mite\s+de\s+consultas|fecha\s+limite\s+de\s+consultas|consultas\s+hasta)\s*[:\-]?\s*(?P<value>\d{1,2}/\d{1,2}/\d{4}(?:\s+\d{1,2}[:.]\d{2})?)", 0.98),
            ],
            normalize_datetime_value,
        ),
    ]

    for fact_name, patterns, normalizer in definitions:
        fact = first_match_fact(page_number, page_text, fact_name, patterns, normalizer)
        if fact is not None:
            facts.append(fact)

    facts.extend(_extract_award_pair_facts_from_lines(page_number, page_text))

    fact_by_name = {fact.fact_name: fact for fact in facts}
    if "award_supplier_tax_id" in fact_by_name and "award_supplier_name" in fact_by_name:
        fact_by_name["award_supplier_name"].confidence = max(fact_by_name["award_supplier_name"].confidence, 0.98)
        facts = list(fact_by_name.values())

    return facts


def extract_structured_facts(page_texts: list[DocumentPageText]) -> list[CandidateFact]:
    by_fact: dict[str, CandidateFact] = {}
    for page in sorted(page_texts, key=lambda item: item.page_number):
        for fact in extract_facts_from_page(page.page_number, page.text_content):
            by_fact[fact.fact_name] = choose_better_fact(by_fact.get(fact.fact_name), fact)
    return list(by_fact.values())


class ExtractStructuredFactsService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager

    def run(self, limit: int | None = None) -> StructuredExtractionResult:
        with self._session_manager.session() as session:
            run = ExtractionRun(
                extractor_name=STRUCTURED_FACT_EXTRACTOR_NAME,
                status="running",
                started_at=datetime.now(UTC),
            )
            session.add(run)
            session.commit()

            try:
                query = (
                    select(Document)
                    .where(Document.text_extraction_status.in_(("completed", "completed_partial")))
                    .order_by(Document.text_extracted_at.desc(), Document.created_at.desc())
                )
                documents = session.scalars(query).all()
                documents.sort(
                    key=lambda document: document_priority_sort_key(
                        document_type=document.document_type,
                        file_name=document.file_name,
                        title=document.title,
                        metadata_json=document.metadata_json,
                        downloaded_at=document.text_extracted_at or document.downloaded_at,
                        created_at=document.created_at,
                    )
                )
                if limit is not None:
                    documents = documents[:limit]

                facts_written = 0
                for document in documents:
                    page_texts = session.scalars(
                        select(DocumentPageText)
                        .where(DocumentPageText.document_id == document.id)
                        .order_by(DocumentPageText.page_number.asc())
                    ).all()
                    extracted = extract_structured_facts(page_texts)

                    existing = session.scalars(
                        select(ExtractedFact).where(
                            ExtractedFact.document_id == document.id,
                            ExtractedFact.extractor_name == STRUCTURED_FACT_EXTRACTOR_NAME,
                        )
                    ).all()
                    for item in existing:
                        session.delete(item)
                    session.flush()

                    for fact in extracted:
                        session.add(
                            ExtractedFact(
                                extraction_run_id=run.id,
                                document_id=document.id,
                                fact_name=fact.fact_name,
                                fact_value=fact.fact_value,
                                fact_value_text=fact.fact_value_text,
                                fact_value_num=fact.fact_value_num,
                                unit=fact.unit,
                                source_snippet=fact.source_snippet,
                                page_from=fact.page_from,
                                page_to=fact.page_to,
                                confidence=fact.confidence,
                                extractor_name=fact.extractor_name,
                            )
                        )
                        facts_written += 1

                run.status = "completed"
                run.finished_at = datetime.now(UTC)
                run.documents_seen = len(documents)
                run.facts_written = facts_written
                session.commit()
            except Exception as exc:
                run.status = "failed"
                run.finished_at = datetime.now(UTC)
                run.error_summary = str(exc)
                session.commit()
                raise

        return StructuredExtractionResult(
            extraction_run_id=str(run.id),
            documents_seen=run.documents_seen,
            facts_written=facts_written if 'facts_written' in locals() else 0,
        )
