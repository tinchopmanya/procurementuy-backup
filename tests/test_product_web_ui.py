import re

import pytest

pytest.importorskip("httpx")

from fastapi.testclient import TestClient

from app.main import create_app


def build_client() -> TestClient:
    return TestClient(create_app())


def test_product_ui_is_served_from_api_separately_from_operational_shell() -> None:
    client = build_client()

    response = client.get("/product/")

    assert response.status_code == 200
    assert "Product Surface Procurement" in response.text
    assert "Explorer de oportunidades" in response.text
    assert "/api/v1/product/tenders" in response.text
    assert "/api/v1/product/filters/options" in response.text
    assert "/api/v1/product/suppliers/${encodeURIComponent(rut)}/profile" in response.text
    assert "/api/v1/product/taxonomies/${type}/tree" in response.text
    assert "/api/v1/product/alerts/profiles" in response.text
    assert "/api/v1/product/watches" in response.text
    assert "/api/v1/product/alerts/preview" in response.text
    assert "/api/v1/product/documents/${encodeURIComponent(id)}/summary" in response.text
    assert "/api/v1/product/documents/${encodeURIComponent(id)}/ask" in response.text
    assert "Volver al explorer" in response.text
    assert "Evidence-first" in response.text
    assert "Supplier profile de producto" in response.text
    assert "Faceta de contratacion" in response.text
    assert "Saved search y alert profile" in response.text
    assert "Document Q&A y summary" in response.text
    assert "Rank" in response.text
    assert "section_label" in response.text
    assert "evidence_type" in response.text
    assert "insufficient_evidence_reason" in response.text
    assert "segment_id" in response.text
    assert "segment_type" in response.text
    assert "retrieval_score" in response.text
    assert "match_signals" in response.text
    assert "segment_source" in response.text
    assert "grounding_group_id" in response.text
    assert "grounding_reason" in response.text
    assert "page_window" in response.text
    assert response.headers["cache-control"] == "no-store, no-cache, must-revalidate"
    assert response.headers["pragma"] == "no-cache"
    assert response.headers["expires"] == "0"


def test_product_ui_v2_is_served_from_api_with_demo_toggle_off_by_default() -> None:
    client = build_client()

    response = client.get("/product-v2/")

    assert response.status_code == 200
    assert "PliegoClaro Licitaciones" in response.text
    assert "Explorer comercial" in response.text
    assert "Producto: iniciando" in response.text
    assert "/shell-assets/session.js" in response.text
    assert "ENABLE_DEMO_DATA = false" in response.text
    assert "/api/v1/product/tenders" in response.text
    assert "/api/v1/product/filters/options" in response.text
    assert "/api/v1/product/intelligence-overview" in response.text
    assert "Dossier del tender / espacio de decision" in response.text
    assert "Resumen de inteligencia observable" in response.text
    assert "buildOverviewRiskHighlights" in response.text
    assert "Senales rapidas de riesgo" in response.text
    assert "Plazo corto" in response.text
    assert "Cobertura documental incompleta" in response.text
    assert "Sin cobertura documental" in response.text
    assert "Profundizar solo si hace falta" in response.text
    assert "Cobertura actual" in response.text
    assert "Decision y cobertura" in response.text
    assert "Documentos clave para decidir" in response.text
    assert "Hallazgos clave" in response.text
    assert "Dossier de evidencia" in response.text
    assert "Contexto de proveedor / historico" in response.text
    assert "Siguiente accion sugerida" in response.text
    assert "Copiar link" in response.text
    assert "data-key-document-focus" in response.text
    assert "data-key-document-evidence" in response.text
    assert "Top corto de documentos priorizados" in response.text
    assert "Abrir mejor evidencia" in response.text
    assert "Ver evidencia" in response.text
    assert "Mejor evidencia priorizada" in response.text
    assert "Top corto de senales documentales" in response.text
    assert "buildPricingIntelligenceHref" in response.text
    assert "buildImportCostEstimatorHref" in response.text
    assert "buildCompetitorConcentrationHref" in response.text
    assert "buildRiskRadarHref" in response.text
    assert "Abrir detalle de pricing" in response.text
    assert "Abrir radar de riesgo" in response.text
    assert "Abrir proxy de importacion" in response.text
    assert "/pricing-intelligence-v1/" in response.text
    assert "/import-cost-estimator-v1/" in response.text
    assert "/award-price-benchmark-v1/" in response.text
    assert "data-key-fact-open" in response.text
    assert "evidence=best" in response.text
    assert response.headers["cache-control"] == "no-store, no-cache, must-revalidate"
    assert response.headers["pragma"] == "no-cache"
    assert response.headers["expires"] == "0"


def test_marketing_shell_routes_are_served_from_api() -> None:
    client = build_client()

    route_expectations = {
        "/": "PliegoClaro Licitaciones",
        "/access": "Configura una sesion simple de piloto",
        "/account": "Cuenta y espacio activos",
        "/pricing": "Packaging honesto para piloto y operacion manual",
        "/help": "Como usar el piloto en 4 pasos",
    }

    for route, marker in route_expectations.items():
        response = client.get(route)
        assert response.status_code == 200
        assert marker in response.text

    favicon = client.get("/favicon.ico")
    assert favicon.status_code == 200
    assert favicon.headers["content-type"].startswith("image/svg+xml")


def test_product_ui_uses_only_product_contracts_and_not_legacy_operational_endpoints() -> None:
    client = build_client()

    response = client.get("/product/")

    assert response.status_code == 200
    html = response.text
    product_fetches = re.findall(r'apiFetch\("([^"]+)"\)', html)
    assert "/api/v1/product/filters/options" in product_fetches
    assert "/api/v1/product/tenders?" in html
    assert "loadTenderDetail" in html
    assert "loadSupplierProfile" in html
    assert "loadTaxonomyTrees" in html
    assert "loadAlertProfiles" in html
    assert "loadWatches" in html
    assert "previewCurrentFilters" in html
    assert "createAlertProfile" in html
    assert "createWatch" in html
    assert "loadDocumentSummary" in html
    assert "askDocumentQuestion" in html
    assert "renderDocumentQaPanel" in html
    assert "/api/v1/product/tenders/${encodeURIComponent(id)}" in html
    assert "/api/v1/product/suppliers/${encodeURIComponent(rut)}/profile" in html
    assert "/api/v1/product/taxonomies/${type}/tree" in html
    assert "/api/v1/product/documents/${encodeURIComponent(id)}/summary" in html
    assert "/api/v1/product/documents/${encodeURIComponent(id)}/ask" in html
    assert "/api/v1/tenders" not in html
    assert "/api/v1/alerts" not in html
    assert "/api/v1/tasks" not in html
    assert "/api/v1/admin/" not in html
    assert "/api/v1/discovery/" not in html
    assert "/api/v1/suppliers/" not in html


def test_product_ui_declares_loading_empty_and_error_states() -> None:
    client = build_client()

    response = client.get("/product/")

    assert response.status_code == 200
    html = response.text
    assert "Cargando explorer de producto" in html
    assert "No hay resultados para esta combinacion de filtros." in html
    assert "No se pudo cargar la surface de producto." in html
    assert "Todavia no hay supplier resuelto con evidencia suficiente en este contrato." in html
    assert "El contrato actual no expone rubros supplier-grade" in html
    assert "La taxonomia SICE todavia no tiene base suficiente en el contrato actual." in html
    assert "la product API expone nodos flat por organismo" in html
    assert "No hay alert profiles guardados para este workspace todavia." in html
    assert "No hay watches guardados para este workspace todavia." in html
    assert "Todavia no hay preview ejecutado." in html
    assert "Todavia no abriste el summary de este documento." in html
    assert "Todavia no hiciste una pregunta sobre este documento." in html
    assert "Cargando summary del documento..." in html
    assert "Buscando evidencia en el documento..." in html
    assert "No hay evidencia suficiente en este documento para responder esa pregunta." in html
    assert "Motivo de evidencia insuficiente" in html
    assert "seccion y rango coherentes antes de caer a snippets aislados" in html
