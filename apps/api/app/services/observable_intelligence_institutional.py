from __future__ import annotations

from datetime import UTC, date, datetime
import re
import uuid

from sqlalchemy import select

from app.schemas.observable_intelligence import ObservableIntelligenceAdapterPreview
from app.services.observable_intelligence import ObservableIntelligenceBuilder
from app.services.observable_intelligence_language import ObservableIntelligenceLanguage
from app.services.observable_intelligence_notes import ObservableIntelligenceNotes
from app.services.observable_intelligence_summary import ObservableIntelligenceSummaryBuilder
from app.services.supplier import collect_tender_enrichment_map
from procurement_db.models import TcrResolution, Tender


class InstitutionalObservableIntelligenceService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager

    def get_tcr_overview(
        self,
        *,
        organization_name: str | None = None,
        tender_id_or_external_id: str | None = None,
        limit: int = 5,
    ) -> ObservableIntelligenceAdapterPreview:
        with self._session_manager.session() as session:
            tender = None
            resolved_organization_name = organization_name
            context_type = "organization_name"
            context_key = organization_name or "unknown"
            context_label = organization_name
            if tender_id_or_external_id:
                tender = self._get_tender(session, tender_id_or_external_id)
                enrichment = collect_tender_enrichment_map(session, [tender.id], allow_text_resolution=True).get(tender.id, {})
                resolved_organization_name = resolved_organization_name or enrichment.get("organization_name")
                context_type = "tender"
                context_key = tender.external_id
                context_label = resolved_organization_name or tender.title

            rows = self._match_tcr_rows(
                session,
                organization_name=resolved_organization_name,
                limit=max(1, min(limit, 10)),
            )

            latest_date = rows[0].resolution_date if rows else None
            recent_count = sum(
                1
                for row in rows
                if row.resolution_date and row.resolution_date >= date(2022, 1, 1)
            )
            rows_without_summary = sum(1 for row in rows if not (row.summary or "").strip())

            coverage = "insufficient"
            if len(rows) >= 3 and recent_count >= 1:
                coverage = "strong"
            elif rows:
                coverage = "partial"

            warnings: list[str] = []
            if not rows:
                warnings.append(ObservableIntelligenceLanguage.missing_observed_context_warning("resoluciones TCR"))
            else:
                warnings.append(ObservableIntelligenceLanguage.heuristic_match_warning("contexto institucional"))
            if rows_without_summary:
                warnings.append(ObservableIntelligenceLanguage.partial_detail_warning("las resoluciones observadas"))

            notes: list[str] = []
            if rows:
                notes.append(
                    ObservableIntelligenceLanguage.observed_records_note(
                        len(rows),
                        singular="resolucion",
                        plural="resoluciones",
                        qualifier="para el organismo en el contexto actual",
                    )
                )
            if latest_date:
                notes.append(ObservableIntelligenceLanguage.latest_visible_note(latest_date.isoformat()))

            coverage_notes = [
                "La lectura institucional se arma sobre resoluciones TCR persistidas.",
                "El adapter piloto no usa tenders, awards ni documentos como fuente principal.",
            ]
            if rows:
                coverage_notes.append(ObservableIntelligenceNotes.visible_evidence_note("resoluciones observables"))
            else:
                coverage_notes.append(ObservableIntelligenceNotes.missing_context_note("resoluciones observables"))
            if rows_without_summary:
                coverage_notes.append(ObservableIntelligenceNotes.partial_note("el detalle resumido disponible"))

            signals = []
            if recent_count:
                signals.append(
                    ObservableIntelligenceBuilder.build_signal(
                        code="actividad_tcr_reciente",
                        label="Actividad TCR reciente",
                        summary="Hay resoluciones relativamente recientes asociadas al organismo consultado.",
                        severity="medium" if coverage == "strong" else "low",
                        evidence=ObservableIntelligenceBuilder.build_evidence_reference(
                            source_label=rows[0].title if rows else "TCR",
                            snippet=(rows[0].summary or "")[:240] if rows else None,
                            href=rows[0].source_url if rows else None,
                        ),
                    )
                )
            if len(rows) >= 3:
                signals.append(
                    ObservableIntelligenceBuilder.build_signal(
                        code="multiples_resoluciones_tcr",
                        label="Multiples resoluciones observadas",
                        summary="El organismo aparece con varias resoluciones TCR en el universo institucional visible.",
                        severity="medium",
                        evidence=ObservableIntelligenceBuilder.build_evidence_reference(
                            source_label="TCR",
                            snippet=f"{len(rows)} resoluciones visibles para el organismo.",
                        ),
                    )
                )
            if rows_without_summary:
                signals.append(
                    ObservableIntelligenceBuilder.build_signal(
                        code="resumen_institucional_parcial",
                        label="Resumen institucional parcial",
                        summary="No todas las resoluciones visibles tienen resumen suficiente para lectura contextual.",
                        severity="low",
                        evidence=ObservableIntelligenceBuilder.build_evidence_reference(
                            source_label="TCR",
                            snippet=f"{rows_without_summary} resoluciones sin resumen util.",
                        ),
                    )
                )

            summary = ObservableIntelligenceSummaryBuilder.build_overview_summary(
                coverage_level=coverage,
                confidence_level=coverage,
                warning_count=len(warnings),
                signal_count=len(signals),
                has_visible_evidence=bool(rows),
                insufficiency_markers=ObservableIntelligenceNotes.count_markers(not rows, rows_without_summary),
                strong_subject="Hay contexto institucional observable suficiente para una lectura inicial del organismo.",
                partial_subject="Hay contexto institucional parcial que sirve como referencia complementaria.",
                insufficient_subject="No hay contexto institucional suficiente para una lectura observable firme.",
            )

            deep_links = [
                ObservableIntelligenceBuilder.build_deep_link(
                    key=f"tcr_resolution_{row.external_id}",
                    label=row.title,
                    href=row.source_url,
                )
                for row in rows[:3]
                if row.source_url
            ]
            actions = []
            if tender is not None:
                actions.append(
                    ObservableIntelligenceBuilder.build_action(
                        key="tender_enrichment",
                        label=ObservableIntelligenceLanguage.open_context_label("enrichment del tender"),
                        href=f"/api/v1/tenders/{tender.external_id}/enrichment",
                    )
                )

            overview = ObservableIntelligenceBuilder.build_intelligence_overview(
                summary=summary,
                confidence_level=coverage,
                notes=notes,
                coverage=ObservableIntelligenceBuilder.build_coverage_summary(
                    coverage=coverage,
                    sources_available=["tcr_resolutions"] if rows else [],
                    sources_missing=[] if rows else ["tcr_resolutions"],
                    notes=coverage_notes,
                ),
                warnings=ObservableIntelligenceBuilder.build_warnings(warnings),
                disclaimers=ObservableIntelligenceBuilder.build_disclaimers(
                    [
                        "El contexto institucional TCR es complementario y no reemplaza lectura juridica o administrativa.",
                        ObservableIntelligenceLanguage.read_only_disclaimer(),
                    ]
                ),
                actions=actions,
                deep_links=deep_links,
                blocks=[
                    ObservableIntelligenceBuilder.build_insight_block(
                        key="institutional_context",
                        title="Contexto institucional TCR",
                        confidence=coverage,
                        coverage=coverage,
                        summary=summary,
                        notes=notes,
                        signals=signals,
                    ),
                    ObservableIntelligenceBuilder.build_insight_block(
                        key="observed_resolutions",
                        title="Resoluciones observadas",
                        confidence=coverage,
                        coverage=coverage,
                        summary=(
                            f"Se detectaron {len(rows)} resoluciones TCR asociadas heuristicamente al organismo."
                            if rows
                            else "No se detectaron resoluciones TCR asociadas al organismo bajo el criterio actual."
                        ),
                        notes=[
                            *(f"{row.resolution_date.isoformat() if row.resolution_date else 'sin fecha'} - {row.title}" for row in rows[:3])
                        ],
                    ),
                ],
            )

            return ObservableIntelligenceAdapterPreview(
                vertical="institutional_tcr",
                context_type=context_type,
                context_key=context_key,
                context_label=context_label,
                overview=overview,
            )

    def _get_tender(self, session, tender_id_or_external_id: str) -> Tender:
        tender = None
        try:
            tender_uuid = uuid.UUID(tender_id_or_external_id)
        except ValueError:
            tender = session.scalar(select(Tender).where(Tender.external_id == tender_id_or_external_id))
        else:
            tender = session.scalar(select(Tender).where(Tender.id == tender_uuid))
        if tender is None:
            raise LookupError(f"Tender '{tender_id_or_external_id}' not found")
        return tender

    def _match_tcr_rows(
        self,
        session,
        *,
        organization_name: str | None,
        limit: int,
    ) -> list[TcrResolution]:
        normalized = self._normalize_name(organization_name)
        if not normalized:
            return []
        token = normalized[:24]
        return session.scalars(
            select(TcrResolution)
            .where(TcrResolution.organization_normalized.like(f"%{token}%"))
            .order_by(TcrResolution.resolution_date.desc().nullslast(), TcrResolution.created_at.desc())
            .limit(limit)
        ).all()

    def _normalize_name(self, value: str | None) -> str | None:
        cleaned = re.sub(r"\s+", " ", (value or "").strip()).upper()
        return cleaned or None
