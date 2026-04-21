from __future__ import annotations

from app.services.observable_intelligence_language import ObservableIntelligenceLanguage


class ObservableIntelligenceSummaryBuilder:
    _LEVEL_RANK = {
        "insufficient": 0,
        "partial": 1,
        "strong": 2,
    }

    @classmethod
    def resolve_summary_level(
        cls,
        *,
        coverage_level: str | None = None,
        confidence_level: str | None = None,
    ) -> str:
        normalized_coverage = ObservableIntelligenceLanguage.normalize_level(coverage_level)
        normalized_confidence = ObservableIntelligenceLanguage.normalize_level(
            confidence_level,
            default=normalized_coverage,
        )
        return min(
            (normalized_coverage, normalized_confidence),
            key=lambda value: cls._LEVEL_RANK.get(value, 0),
        )

    @classmethod
    def build_overview_summary(
        cls,
        *,
        coverage_level: str | None = None,
        confidence_level: str | None = None,
        warning_count: int = 0,
        signal_count: int = 0,
        has_visible_evidence: bool = False,
        insufficiency_markers: int = 0,
        strong_subject: str = "Hay suficiente contexto observable para una lectura inicial.",
        partial_subject: str = "Hay contexto observable parcial y conviene profundizar en el detalle.",
        insufficient_subject: str = "El contexto observable sigue siendo insuficiente para una lectura firme.",
    ) -> str:
        level = cls.resolve_summary_level(
            coverage_level=coverage_level,
            confidence_level=confidence_level,
        )
        summary = ObservableIntelligenceLanguage.overview_summary(
            level,
            strong_subject=strong_subject,
            partial_subject=partial_subject,
            insufficient_subject=insufficient_subject,
        )
        suffix = cls._build_suffix(
            level=level,
            warning_count=warning_count,
            signal_count=signal_count,
            has_visible_evidence=has_visible_evidence,
            insufficiency_markers=insufficiency_markers,
        )
        if suffix:
            return f"{summary} {suffix}"
        return summary

    @staticmethod
    def _build_suffix(
        *,
        level: str,
        warning_count: int,
        signal_count: int,
        has_visible_evidence: bool,
        insufficiency_markers: int,
    ) -> str | None:
        if level == "strong":
            if signal_count > 0 or has_visible_evidence:
                return "Hay senales observables visibles para contextualizar la lectura."
            return None
        if level == "partial":
            if insufficiency_markers > 0:
                return "Parte del contexto visible sigue condicionado por coverage incompleta."
            if signal_count > 0 or has_visible_evidence:
                return "Ya hay senales visibles para orientar una lectura preliminar."
            if warning_count > 0:
                return "Conviene leer el contexto con cautela antes de sacar conclusiones mas firmes."
            return None
        if insufficiency_markers > 0 or warning_count > 0:
            return "Conviene evitar conclusiones fuertes hasta contar con mejor coverage o evidencia visible."
        return None
