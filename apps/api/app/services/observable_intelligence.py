from __future__ import annotations

from collections.abc import Sequence

from app.schemas.observable_intelligence import (
    ObservableAction,
    ObservableCoverageSummary,
    ObservableDeepLink,
    ObservableDisclaimer,
    ObservableEvidenceReference,
    ObservableInsightBlock,
    ObservableIntelligenceOverview,
    ObservableSignal,
    ObservableWarning,
)


class ObservableIntelligenceBuilder:
    @staticmethod
    def dedupe_text_values(values: Sequence[str]) -> list[str]:
        seen: set[str] = set()
        deduped: list[str] = []
        for value in values:
            normalized = str(value).strip()
            if not normalized or normalized in seen:
                continue
            seen.add(normalized)
            deduped.append(normalized)
        return deduped

    @classmethod
    def build_coverage_summary(
        cls,
        *,
        coverage: str,
        sources_available: Sequence[str] | None = None,
        sources_missing: Sequence[str] | None = None,
        notes: Sequence[str] | None = None,
    ) -> ObservableCoverageSummary:
        return ObservableCoverageSummary(
            coverage=coverage,
            sources_available=cls.dedupe_text_values(sources_available or []),
            sources_missing=cls.dedupe_text_values(sources_missing or []),
            notes=cls.dedupe_text_values(notes or []),
        )

    @staticmethod
    def build_warning(message: str, *, code: str | None = None) -> ObservableWarning:
        return ObservableWarning(message=message.strip(), code=code)

    @classmethod
    def build_warnings(
        cls,
        values: Sequence[str],
        *,
        code: str | None = None,
    ) -> list[ObservableWarning]:
        return [cls.build_warning(value, code=code) for value in cls.dedupe_text_values(values)]

    @staticmethod
    def build_disclaimer(message: str) -> ObservableDisclaimer:
        return ObservableDisclaimer(message=message.strip())

    @classmethod
    def build_disclaimers(cls, values: Sequence[str]) -> list[ObservableDisclaimer]:
        return [cls.build_disclaimer(value) for value in cls.dedupe_text_values(values)]

    @staticmethod
    def build_action(*, key: str, label: str, href: str) -> ObservableAction:
        return ObservableAction(key=key, label=label, href=href)

    @staticmethod
    def build_deep_link(*, key: str, label: str, href: str) -> ObservableDeepLink:
        return ObservableDeepLink(key=key, label=label, href=href)

    @staticmethod
    def build_evidence_reference(
        *,
        source_label: str | None = None,
        snippet: str | None = None,
        page_from: int | None = None,
        page_to: int | None = None,
        href: str | None = None,
    ) -> ObservableEvidenceReference:
        return ObservableEvidenceReference(
            source_label=source_label,
            snippet=snippet,
            page_from=page_from,
            page_to=page_to,
            href=href,
        )

    @staticmethod
    def build_signal(
        *,
        code: str,
        label: str,
        summary: str,
        severity: str | None = None,
        evidence: ObservableEvidenceReference | None = None,
    ) -> ObservableSignal:
        return ObservableSignal(
            code=code,
            label=label,
            summary=summary,
            severity=severity,
            evidence=evidence,
        )

    @classmethod
    def build_insight_block(
        cls,
        *,
        key: str,
        title: str,
        confidence: str | None = None,
        coverage: str | None = None,
        summary: str | None = None,
        notes: Sequence[str] | None = None,
        signals: Sequence[ObservableSignal] | None = None,
    ) -> ObservableInsightBlock:
        return ObservableInsightBlock(
            key=key,
            title=title,
            confidence=confidence,
            coverage=coverage,
            summary=summary.strip() if summary else None,
            notes=cls.dedupe_text_values(notes or []),
            signals=list(signals or []),
        )

    @classmethod
    def build_intelligence_overview(
        cls,
        *,
        summary: str,
        confidence_level: str,
        coverage: ObservableCoverageSummary,
        notes: Sequence[str] | None = None,
        warnings: Sequence[ObservableWarning] | None = None,
        disclaimers: Sequence[ObservableDisclaimer] | None = None,
        actions: Sequence[ObservableAction] | None = None,
        deep_links: Sequence[ObservableDeepLink] | None = None,
        blocks: Sequence[ObservableInsightBlock] | None = None,
    ) -> ObservableIntelligenceOverview:
        return ObservableIntelligenceOverview(
            summary=summary.strip(),
            confidence_level=confidence_level,
            notes=cls.dedupe_text_values(notes or []),
            coverage=coverage,
            warnings=list(warnings or []),
            disclaimers=list(disclaimers or []),
            actions=list(actions or []),
            deep_links=list(deep_links or []),
            blocks=list(blocks or []),
        )
