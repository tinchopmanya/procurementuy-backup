from __future__ import annotations


class ObservableIntelligenceLanguage:
    _LEVEL_MAP = {
        "high": "strong",
        "strong": "strong",
        "sufficient": "strong",
        "medium": "partial",
        "partial": "partial",
        "low": "insufficient",
        "insufficient": "insufficient",
        "weak": "insufficient",
    }

    @classmethod
    def normalize_level(cls, value: str | None, *, default: str = "insufficient") -> str:
        normalized = str(value or "").strip().lower()
        return cls._LEVEL_MAP.get(normalized, default)

    @classmethod
    def overview_summary(
        cls,
        confidence_level: str,
        *,
        strong_subject: str = "Hay suficiente contexto observable para una lectura inicial.",
        partial_subject: str = "Hay contexto observable parcial y conviene profundizar en el detalle.",
        insufficient_subject: str = "El contexto observable sigue siendo insuficiente para una lectura firme.",
    ) -> str:
        level = cls.normalize_level(confidence_level)
        if level == "strong":
            return strong_subject
        if level == "partial":
            return partial_subject
        return insufficient_subject

    @staticmethod
    def drilldown_note() -> str:
        return "Los links profundos permiten ampliar contexto sin duplicar toda la vista principal."

    @staticmethod
    def complementary_disclaimer() -> str:
        return "Esta lectura observable es complementaria y no reemplaza criterio experto o de dominio."

    @staticmethod
    def read_only_disclaimer() -> str:
        return "Esta lectura es read-only y resume solo contexto observable disponible."

    @staticmethod
    def open_detail_label(subject_label: str) -> str:
        return f"Abrir detalle de {subject_label.strip()}"

    @staticmethod
    def open_context_label(subject_label: str) -> str:
        return f"Abrir contexto de {subject_label.strip()}"

    @staticmethod
    def observed_records_note(
        count: int,
        *,
        singular: str = "elemento",
        plural: str = "elementos",
        qualifier: str = "en el contexto actual",
    ) -> str:
        noun = singular if count == 1 else plural
        return f"Se observaron {count} {noun} {qualifier}."

    @staticmethod
    def latest_visible_note(value: str) -> str:
        return f"La observacion mas reciente visible es de {value}."

    @staticmethod
    def missing_observed_context_warning(subject_label: str) -> str:
        return f"No se observaron datos suficientes de {subject_label.strip()} en el contexto actual."

    @staticmethod
    def heuristic_match_warning(subject_label: str) -> str:
        return f"El matching actual de {subject_label.strip()} usa una heuristica visible y debe leerse con cautela."

    @staticmethod
    def partial_detail_warning(subject_label: str) -> str:
        return f"Parte de {subject_label.strip()} no tiene detalle suficiente y reduce la interpretacion del contexto."

    @staticmethod
    def generic_signal_summary(level: str) -> str:
        normalized = ObservableIntelligenceLanguage.normalize_level(level)
        if normalized == "strong":
            return "La senal observable es consistente dentro del coverage disponible."
        if normalized == "partial":
            return "La senal observable existe, pero el contexto sigue incompleto."
        return "La senal observable sigue siendo debil o insuficiente."
