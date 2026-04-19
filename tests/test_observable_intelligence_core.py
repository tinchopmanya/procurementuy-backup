from app.services.observable_intelligence import ObservableIntelligenceBuilder
from app.services.observable_intelligence_language import ObservableIntelligenceLanguage
from app.services.observable_intelligence_notes import ObservableIntelligenceNotes
from app.services.observable_intelligence_summary import ObservableIntelligenceSummaryBuilder


def test_observable_intelligence_builder_dedupes_contract_values() -> None:
    coverage = ObservableIntelligenceBuilder.build_coverage_summary(
        coverage="partial",
        sources_available=["pricing_intelligence", "pricing_intelligence", "risk_summary"],
        sources_missing=["award_price_benchmark", "award_price_benchmark"],
        notes=["Falta benchmark fuerte.", "Falta benchmark fuerte.", "Coverage documental parcial."],
    )

    assert coverage.coverage == "partial"
    assert coverage.sources_available == ["pricing_intelligence", "risk_summary"]
    assert coverage.sources_missing == ["award_price_benchmark"]
    assert coverage.notes == ["Falta benchmark fuerte.", "Coverage documental parcial."]


def test_observable_intelligence_builder_builds_overview_with_blocks_actions_and_links() -> None:
    overview = ObservableIntelligenceBuilder.build_intelligence_overview(
        summary="Hay suficiente contexto observable para una lectura inicial.",
        confidence_level="partial",
        notes=["Abrir slices solo si hace falta mayor trazabilidad."],
        coverage=ObservableIntelligenceBuilder.build_coverage_summary(
            coverage="partial",
            sources_available=["pricing_intelligence", "risk_summary"],
            sources_missing=["import_cost_proxy"],
            notes=["El proxy importador sigue incompleto."],
        ),
        warnings=ObservableIntelligenceBuilder.build_warnings(
            ["Hay contexto parcial.", "Hay contexto parcial."],
            code="partial_context",
        ),
        disclaimers=ObservableIntelligenceBuilder.build_disclaimers(
            ["No reemplaza criterio comercial.", "No reemplaza criterio comercial."]
        ),
        actions=[
            ObservableIntelligenceBuilder.build_action(
                key="product_v2",
                label="Abrir tender",
                href="/product-v2/#/tender/demo-1",
            )
        ],
        deep_links=[
            ObservableIntelligenceBuilder.build_deep_link(
                key="risk_radar",
                label="Abrir radar",
                href="/risk-radar-v2/?tender_id=demo-1&mode=live",
            )
        ],
        blocks=[
            ObservableIntelligenceBuilder.build_insight_block(
                key="risk_radar",
                title="Risk radar",
                confidence="partial",
                coverage="partial",
                summary="La cobertura documental sigue incompleta.",
                notes=["Todavia hay un documento pendiente."],
                signals=[
                    ObservableIntelligenceBuilder.build_signal(
                        code="cobertura_documental_incompleta",
                        label="Cobertura documental incompleta",
                        summary="Queda un documento sin parsear.",
                        severity="medium",
                        evidence=ObservableIntelligenceBuilder.build_evidence_reference(
                            source_label="Coverage documental",
                            snippet="1 documento pendiente",
                            href="/product-v2/#/tender/demo-1",
                        ),
                    )
                ],
            )
        ],
    )

    assert overview.confidence_level == "partial"
    assert overview.coverage.sources_missing == ["import_cost_proxy"]
    assert overview.warnings[0].code == "partial_context"
    assert overview.disclaimers[0].message == "No reemplaza criterio comercial."
    assert overview.actions[0].key == "product_v2"
    assert overview.deep_links[0].key == "risk_radar"
    assert overview.blocks[0].signals[0].code == "cobertura_documental_incompleta"


def test_observable_intelligence_language_neutral_helpers_remain_deterministic() -> None:
    assert ObservableIntelligenceLanguage.normalize_level("high") == "strong"
    assert ObservableIntelligenceLanguage.normalize_level("medium") == "partial"
    assert ObservableIntelligenceLanguage.normalize_level("weak") == "insufficient"
    assert (
        ObservableIntelligenceLanguage.overview_summary("partial")
        == "Hay contexto observable parcial y conviene profundizar en el detalle."
    )
    assert ObservableIntelligenceLanguage.drilldown_note() == (
        "Los links profundos permiten ampliar contexto sin duplicar toda la vista principal."
    )
    assert ObservableIntelligenceLanguage.complementary_disclaimer() == (
        "Esta lectura observable es complementaria y no reemplaza criterio experto o de dominio."
    )
    assert ObservableIntelligenceLanguage.open_detail_label("pricing") == "Abrir detalle de pricing"
    assert ObservableIntelligenceLanguage.open_context_label("graph-v1") == "Abrir contexto de graph-v1"
    assert (
        ObservableIntelligenceLanguage.missing_observed_context_warning("registros institucionales")
        == "No se observaron datos suficientes de registros institucionales en el contexto actual."
    )


def test_observable_intelligence_summary_builder_composes_neutral_overview_summaries() -> None:
    assert (
        ObservableIntelligenceSummaryBuilder.resolve_summary_level(
            coverage_level="strong",
            confidence_level="partial",
        )
        == "partial"
    )
    assert (
        ObservableIntelligenceSummaryBuilder.build_overview_summary(
            coverage_level="partial",
            confidence_level="partial",
            insufficiency_markers=1,
            signal_count=2,
        )
        == "Hay contexto observable parcial y conviene profundizar en el detalle. "
        "Parte del contexto visible sigue condicionado por coverage incompleta."
    )
    assert (
        ObservableIntelligenceSummaryBuilder.build_overview_summary(
            coverage_level="strong",
            confidence_level="strong",
            has_visible_evidence=True,
        )
        == "Hay suficiente contexto observable para una lectura inicial. "
        "Hay senales observables visibles para contextualizar la lectura."
    )
    assert (
        ObservableIntelligenceSummaryBuilder.build_overview_summary(
            coverage_level="insufficient",
            confidence_level="insufficient",
            warning_count=1,
            insufficiency_markers=1,
        )
        == "El contexto observable sigue siendo insuficiente para una lectura firme. "
        "Conviene evitar conclusiones fuertes hasta contar con mejor coverage o evidencia visible."
    )


def test_observable_intelligence_notes_helpers_remain_neutral_and_deterministic() -> None:
    assert (
        ObservableIntelligenceNotes.insufficient_note("coverage documental")
        == "El contexto observable de coverage documental sigue siendo insuficiente para una lectura firme."
    )
    assert (
        ObservableIntelligenceNotes.partial_note("el detalle resumido disponible")
        == "El contexto observable de el detalle resumido disponible sigue siendo parcial."
    )
    assert (
        ObservableIntelligenceNotes.missing_context_note("contexto importador observable")
        == "No se observo contexto suficiente de contexto importador observable en el contexto actual."
    )
    assert (
        ObservableIntelligenceNotes.visible_evidence_note("resoluciones observables")
        == "Hay evidencia visible de resoluciones observables en el contexto actual."
    )
    assert (
        ObservableIntelligenceNotes.limited_comparability_note("benchmark historico")
        == "La comparabilidad observable de benchmark historico sigue siendo limitada."
    )
    assert (
        ObservableIntelligenceNotes.no_observed_signal_note("riesgos operativos")
        == "No se observaron senales suficientes de riesgos operativos en el contexto actual."
    )
    assert ObservableIntelligenceNotes.count_markers(True, False, 2, 0, None, 1) == 4
