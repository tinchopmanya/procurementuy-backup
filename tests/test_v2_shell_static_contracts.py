from pathlib import Path


def _read(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def test_main_registers_original_and_v2_shell_routes() -> None:
    main_py = _read("apps/api/app/main.py")

    for route in (
        '"/"',
        '"/index.html"',
        '"/access"',
        '"/access/"',
        '"/access.html"',
        '"/login"',
        '"/login/"',
        '"/account"',
        '"/account/"',
        '"/account.html"',
        '"/pricing"',
        '"/pricing/"',
        '"/pricing.html"',
        '"/plans"',
        '"/plans/"',
        '"/help"',
        '"/help/"',
        '"/help.html"',
        '"/favicon.ico"',
        '"/app"',
        '"/app/"',
        '"/app/index.html"',
        '"/product"',
        '"/product/"',
        '"/product/index.html"',
        '"/app-v2"',
        '"/app-v2/"',
        '"/app-v2/index.html"',
        '"/product-v2"',
        '"/product-v2/"',
        '"/product-v2/index.html"',
        '"/graph-v1"',
        '"/graph-v1/"',
        '"/graph-v1/index.html"',
        '"/supplier-v2"',
        '"/supplier-v2/"',
        '"/supplier-v2/index.html"',
        '"/award-price-benchmark-v1"',
        '"/award-price-benchmark-v1/"',
        '"/award-price-benchmark-v1/index.html"',
        '"/competitor-concentration-v1"',
        '"/competitor-concentration-v1/"',
        '"/competitor-concentration-v1/index.html"',
        '"/import-cost-estimator-v1"',
        '"/import-cost-estimator-v1/"',
        '"/import-cost-estimator-v1/index.html"',
        '"/pricing-intelligence-v1"',
        '"/pricing-intelligence-v1/"',
        '"/pricing-intelligence-v1/index.html"',
        '"/risk-radar-v2"',
        '"/risk-radar-v2/"',
        '"/risk-radar-v2/index.html"',
    ):
        assert route in main_py

    assert '"/shell-assets"' in main_py
    assert 'StaticFiles(directory=MARKETING_LANDING_V1_DIR, html=False)' in main_py
    assert 'name="marketing-landing-v1-assets"' in main_py
    assert 'application.mount("/app", StaticFiles(directory=WEB_DIR, html=True), name="web")' in main_py
    assert 'application.mount("/product", StaticFiles(directory=PRODUCT_WEB_DIR, html=True), name="product-web")' in main_py
    assert 'application.mount("/app-v2", StaticFiles(directory=WEB_V2_DIR, html=True), name="web-v2")' in main_py
    assert 'application.mount("/product-v2", StaticFiles(directory=PRODUCT_WEB_V2_DIR, html=True), name="product-web-v2")' in main_py
    assert 'application.mount("/graph-v1", StaticFiles(directory=GRAPH_WEB_V1_DIR, html=True), name="graph-web-v1")' in main_py
    assert 'application.mount("/supplier-v2", StaticFiles(directory=SUPPLIER_WEB_V2_DIR, html=True), name="supplier-web-v2")' in main_py
    assert '"/award-price-benchmark-v1",' in main_py
    assert 'StaticFiles(directory=AWARD_PRICE_BENCHMARK_LAB_V1_DIR, html=True)' in main_py
    assert 'name="award-price-benchmark-web-v1"' in main_py
    assert '"/competitor-concentration-v1",' in main_py
    assert 'StaticFiles(directory=COMPETITOR_CONCENTRATION_LAB_V1_DIR, html=True)' in main_py
    assert 'name="competitor-concentration-web-v1"' in main_py
    assert '"/import-cost-estimator-v1",' in main_py
    assert 'StaticFiles(directory=IMPORT_COST_ESTIMATOR_V1_DIR, html=True)' in main_py
    assert 'name="import-cost-estimator-web-v1"' in main_py
    assert '"/pricing-intelligence-v1",' in main_py
    assert 'StaticFiles(directory=PRICING_INTELLIGENCE_LAB_V1_DIR, html=True)' in main_py
    assert 'name="pricing-intelligence-web-v1"' in main_py
    assert '"/risk-radar-v2",' in main_py
    assert 'StaticFiles(directory=RISK_RADAR_WEB_V2_DIR, html=True)' in main_py
    assert 'name="risk-radar-web-v2"' in main_py


def test_v2_shells_keep_real_fetch_flow_and_opt_in_demo_toggle() -> None:
    web_v1 = _read("apps/web/index.html")
    web_v2 = _read("apps/web_v2/index.html")
    product_v1 = _read("apps/product_web/index.html")
    product_v2 = _read("apps/product_web_v2/index.html")

    # Original shells remain free of v2-specific demo toggles.
    assert "ENABLE_DEMO_DATA" not in web_v1
    assert "ENABLE_DEMO_DATA" not in product_v1

    # V2 shells keep real fetch flow and add explicit opt-in demo mode.
    assert "const ENABLE_DEMO_DATA = false;" in web_v2
    assert "const ENABLE_DEMO_DATA = false;" in product_v2
    assert "fetch(buildApiUrl(path)" in web_v1
    assert "fetch(buildApiUrl(path)" in web_v2
    assert "fetch(buildApiUrl(path)" in product_v1
    assert "fetch(buildApiUrl(path)" in product_v2

    # Product contracts and operational contracts stay wired in their own surfaces.
    assert "/api/v1/product/tenders" in product_v1
    assert "/api/v1/product/tenders" in product_v2
    assert "/api/v1/tenders" in web_v1
    assert "/api/v1/tenders" in web_v2


def test_v2_shells_expose_explicit_ux_states_and_hash_persistence_helpers() -> None:
    web_v2 = _read("apps/web_v2/index.html")
    product_v2 = _read("apps/product_web_v2/index.html")
    product_adapters = _read("apps/product_web_v2/adapters.js")

    # Explicit UX state markers
    assert 'data-state="loading"' in web_v2
    assert 'data-state="error"' in web_v2
    assert 'data-state="empty"' in web_v2
    assert 'data-state="no-documents"' in web_v2
    assert 'data-state="no-evidence"' in web_v2
    assert 'data-state="partial-extraction"' in web_v2
    assert 'data-state="loading"' in product_v2
    assert 'data-state="error"' in product_v2
    assert 'data-state="no-documents"' in product_v2
    assert 'data-state="no-evidence"' in product_v2
    assert 'data-state="partial-extraction"' in product_v2

    # Hash/query persistence and selected-row behavior
    assert "function syncInboxHash()" in web_v2
    assert "function applyInboxStateFromRoute" in web_v2
    assert "selected-row" in web_v2
    assert "function applyFiltersFromRoute" in product_v2
    assert "function syncListHash()" in product_v2
    assert "function applyDetailSectionFocus" in product_v2
    assert "selected_tender_id" in product_v2
    assert 'sort_by: "score_bucket"' in product_adapters
    assert 'id="filter-sort-by"' in product_v2
    assert "data-open-tender" in product_v2
    assert "evidence-group-title" in product_v2
    assert "?section=evidence" in product_v2
    assert 'id="detail-evidence"' in product_v2


def test_v2_shells_define_demo_harness_scenarios_and_banner() -> None:
    web_v2 = _read("apps/web_v2/index.html")
    product_v2 = _read("apps/product_web_v2/index.html")

    for token in (
        "complete",
        "incomplete",
        "partial-extraction",
        "no-documents",
        "no-evidence",
        "empty",
        "error",
    ):
        assert token in web_v2
        assert token in product_v2

    assert "const DEMO_MODE_ACTIVE = Boolean(DEMO_SCENARIO);" in web_v2
    assert "const DEMO_MODE_ACTIVE = Boolean(DEMO_SCENARIO);" in product_v2
    assert "renderDemoScenarioBanner" in web_v2
    assert "renderDemoScenarioBanner" in product_v2
    assert "Demo scenario activo" in web_v2
    assert "Demo scenario activo" in product_v2


def test_v2_adapters_layer_exists_and_is_used_by_live_and_demo_paths() -> None:
    web_adapters = _read("apps/web_v2/adapters.js")
    product_adapters = _read("apps/product_web_v2/adapters.js")
    competitor_provider = _read("apps/competitor_concentration_lab_v1/data_provider.js")
    risk_provider = _read("apps/risk_radar_web_v2/data_provider.js")
    web_v2 = _read("apps/web_v2/index.html")
    product_v2 = _read("apps/product_web_v2/index.html")

    assert "window.WebV2Adapters" in web_adapters
    assert "adaptTenderListItem" in web_adapters
    assert "adaptTenderDetail" in web_adapters
    assert "window.ProductV2Adapters" in product_adapters
    assert "adaptTenderListResponse" in product_adapters
    assert "adaptTenderDetail" in product_adapters
    assert "adaptDocumentItem" in product_adapters
    assert "adaptEvidenceItem" in product_adapters
    assert "adaptFilters" in product_adapters
    assert "adaptIntelligenceOverview" in product_adapters

    assert '<script src="./adapters.js"></script>' in web_v2
    assert '<script src="./adapters.js"></script>' in product_v2
    assert "const ADAPTERS = window.WebV2Adapters;" in web_v2
    assert "const ADAPTERS = window.ProductV2Adapters;" in product_v2
    assert ".map(ADAPTERS.adaptTenderListItem)" in web_v2
    assert "ADAPTERS.adaptTenderListResponse" in product_v2
    assert "ADAPTERS.adaptTenderDetail" in product_v2
    assert "ADAPTERS.adaptIntelligenceOverview" in product_v2
    assert "ADAPTERS.adaptSummaryPayload" in product_v2
    assert "ADAPTERS.adaptAnswerPayload" in product_v2
    assert "/api/v1/product/competitor-concentration" in competitor_provider
    assert "live_not_implemented" not in competitor_provider
    assert "/api/v1/product/risk-radar" in risk_provider
    assert "live_not_implemented" not in risk_provider


def test_graph_v1_surface_contract_and_demo_scaffold_exist() -> None:
    graph_index = _read("apps/graph_web_v1/index.html")
    graph_adapters = _read("apps/graph_web_v1/adapters.js")
    graph_demo = _read("apps/graph_web_v1/demo_data.js")

    assert "vis-network" in graph_index
    assert 'id="graph-canvas"' in graph_index
    assert "const ENABLE_DEMO_DATA = false;" in graph_index
    assert 'fetch(buildApiUrl(path),' in graph_index
    assert "ocid" in graph_index
    assert "tender_id" in graph_index
    assert "supplier_rut" in graph_index
    assert "org_id" in graph_index
    assert 'id="focus-ocid"' in graph_index
    assert 'id="focus-tender-id"' in graph_index
    assert 'id="focus-supplier-rut"' in graph_index
    assert 'id="focus-org-id"' in graph_index
    assert 'id="focus-limit"' in graph_index
    assert 'id="focus-depth"' in graph_index
    assert 'id="apply-focus"' in graph_index
    assert 'id="clear-focus"' in graph_index
    assert 'id="reload-focus"' in graph_index
    assert 'id="copy-link"' in graph_index
    assert 'id="graph-source"' in graph_index
    assert 'id="graph-loading"' in graph_index
    assert 'id="header-scope"' in graph_index
    assert 'id="header-active-filters"' in graph_index
    assert 'id="demo-banner"' in graph_index
    assert 'id="demo-mode-banner"' in graph_index
    assert 'id="node-search"' in graph_index
    assert 'id="fit-graph"' in graph_index
    assert 'id="zoom-in"' in graph_index
    assert 'id="zoom-out"' in graph_index
    assert 'id="toggle-physics"' in graph_index
    assert 'id="graph-counts"' in graph_index
    assert 'id="node-type-filters"' in graph_index
    assert 'id="edge-type-filters"' in graph_index
    assert "function syncFocusFormFromUrl()" in graph_index
    assert "function readFocusFormValues()" in graph_index
    assert "function buildGraphSearch(filters, options = {})" in graph_index
    assert "function updateLocationSearch(filters, options = {})" in graph_index
    assert "function applyFocusFilters()" in graph_index
    assert "function clearFocusFilters()" in graph_index
    assert "function reloadGraphWithCurrentState()" in graph_index
    assert "function copyCurrentLink()" in graph_index
    assert "function zoomGraph(direction)" in graph_index
    assert "function buildVisNode(node, options = {})" in graph_index
    assert "function buildVisEdge(edge, options = {})" in graph_index
    assert "const FIELD_HELP = {" in graph_index
    assert "const RELATION_GROUPS = {" in graph_index
    assert "function renderPropertyCards(rows, { compact = false } = {})" in graph_index
    assert "function getConnectedContext(nodeId, graph = fullGraph)" in graph_index
    assert "function buildResearchSummary(node, context)" in graph_index
    assert "function buildProvenanceRows(node)" in graph_index
    assert 'data-investigation-action="expand-1"' in graph_index
    assert 'data-investigation-action="isolate"' in graph_index
    assert 'data-investigation-action="evidence"' in graph_index
    assert 'data-investigation-action="commercial"' in graph_index
    assert 'data-investigation-action="structure"' in graph_index
    assert 'data-investigation-action="reset-scope"' in graph_index
    assert 'data-help-trigger' in graph_index
    assert 'property-grid-hybrid' in graph_index
    assert 'label-card' in graph_index
    assert "function deselectAndFitGraph()" in graph_index
    assert 'network.on("click", ({ nodes: selected }) => {' in graph_index
    assert 'network.on("dragStart", ({ nodes: dragged }) => {' in graph_index
    assert 'network.on("dragEnd", ({ nodes: dragged }) => {' in graph_index
    assert 'data-demo-banner="true"' in graph_index
    assert "navigator.clipboard.writeText" in graph_index
    assert 'window.history.pushState({}, "", nextUrl);' in graph_index
    assert "window.GraphV1Adapters" in graph_adapters
    assert "adaptGraphPayload" in graph_adapters
    assert "normalizeNode" in graph_adapters
    assert "normalizeEdge" in graph_adapters
    assert "window.GraphV1DemoData" in graph_demo
    assert "procurementScenario" in graph_demo
    for node_type in ("Org", "Tender", "Document", "Rule", "Supplier", "Award", "Item", "Evidence"):
        assert node_type in graph_demo
    for edge_type in ("PUBLISHED", "HAS_DOCUMENT", "YIELDS_RULE", "HAS_ITEM", "BID_BY", "AWARDED_TO", "EVIDENCE_FROM", "SIMILAR_TO"):
        assert edge_type in graph_demo


def test_v2_shells_link_to_graph_v1_without_touching_original_shell_contracts() -> None:
    web_v1 = _read("apps/web/index.html")
    product_v1 = _read("apps/product_web/index.html")
    web_v2 = _read("apps/web_v2/index.html")
    product_v2 = _read("apps/product_web_v2/index.html")

    assert "/graph-v1/" not in web_v1
    assert "/graph-v1/" not in product_v1
    assert "/graph-v1/" in web_v2
    assert "/graph-v1/?tender_id=${encodeURIComponent(tender.id)}" in web_v2
    assert "/graph-v1/?supplier_rut=${encodeURIComponent(supplier.tax_id)}" in web_v2
    assert "/graph-v1/" in product_v2
    assert "/graph-v1/?tender_id=${encodeURIComponent(detail.id)}" in product_v2
    assert "/graph-v1/?supplier_rut=${encodeURIComponent(detail.supplier_summary.rut)}" in product_v2


def test_product_v2_exposes_contextual_link_to_award_benchmark_route_without_embedded_integration() -> None:
    product_v2 = _read("apps/product_web_v2/index.html")

    assert "function buildAwardBenchmarkHref(detail)" in product_v2
    assert 'params.set("tender_id", tenderId);' in product_v2
    assert 'params.set("window_months", "24");' in product_v2
    assert 'params.set("organization_name", detail.org_name);' in product_v2
    assert 'params.set("supplier_tax_id", detail.supplier_summary.rut);' in product_v2
    assert 'return `/award-price-benchmark-v1/?${params.toString()}`;' in product_v2
    assert "Resumen de inteligencia observable" in product_v2
    assert "buildOverviewRiskHighlights" in product_v2
    assert "Senales rapidas de riesgo" in product_v2
    assert "Plazo corto" in product_v2
    assert "Cobertura documental incompleta" in product_v2
    assert "Sin cobertura documental" in product_v2
    assert "Profundizar solo si hace falta" in product_v2
    assert "Abrir detalle de pricing" in product_v2
    assert "Abrir radar de riesgo" in product_v2
    assert "Abrir proxy de importacion" in product_v2
    assert "Abrir concentracion descriptiva" in product_v2
    assert "Abrir benchmark historico" in product_v2


def test_graph_api_contract_files_and_router_wiring_exist() -> None:
    router_v1 = _read("apps/api/app/api/v1/router.py")
    graph_endpoint = _read("apps/api/app/api/v1/endpoints/graph.py")
    graph_schema = _read("apps/api/app/schemas/graph.py")
    graph_service = _read("apps/api/app/services/graph.py")

    assert "include_router(graph_router" in router_v1
    assert '@router.get("/procurement"' in graph_endpoint
    assert "ocid" in graph_endpoint
    assert "tender_id" in graph_endpoint
    assert "supplier_rut" in graph_endpoint
    assert "class ProcurementGraphResponse" in graph_schema
    assert "class GraphNode" in graph_schema
    assert "class GraphEdge" in graph_schema
    assert 'source="postgres"' in graph_service
    assert 'type="PUBLISHED"' in graph_service
    assert 'type="HAS_DOCUMENT"' in graph_service
