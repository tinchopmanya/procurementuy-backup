from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.api.v1.router import router as api_v1_router
from app.core.logging import configure_logging
from app.core.ui import APP_SHELL_HEADERS, APP_VERSION
from procurement_utils.settings import get_settings


WEB_DIR = Path(__file__).resolve().parents[2] / "web"
PRODUCT_WEB_DIR = Path(__file__).resolve().parents[2] / "product_web"
WEB_V2_DIR = Path(__file__).resolve().parents[2] / "web_v2"
PRODUCT_WEB_V2_DIR = Path(__file__).resolve().parents[2] / "product_web_v2"
GRAPH_WEB_V1_DIR = Path(__file__).resolve().parents[2] / "graph_web_v1"
SUPPLIER_WEB_V2_DIR = Path(__file__).resolve().parents[2] / "supplier_web_v2"
MARKETING_LANDING_V1_DIR = Path(__file__).resolve().parents[2] / "marketing_landing_v1"
AWARD_PRICE_BENCHMARK_LAB_V1_DIR = Path(__file__).resolve().parents[2] / "award_price_benchmark_lab_v1"
COMPETITOR_CONCENTRATION_LAB_V1_DIR = Path(__file__).resolve().parents[2] / "competitor_concentration_lab_v1"
IMPORT_COST_ESTIMATOR_V1_DIR = Path(__file__).resolve().parents[2] / "import_cost_estimator_v1"
PRICING_INTELLIGENCE_LAB_V1_DIR = Path(__file__).resolve().parents[2] / "pricing_intelligence_lab_v1"
RISK_RADAR_WEB_V2_DIR = Path(__file__).resolve().parents[2] / "risk_radar_web_v2"


def _render_shell(index_path: Path) -> HTMLResponse:
    html = index_path.read_text(encoding="utf-8")
    rendered = html.replace("__APP_VERSION_VALUE__", APP_VERSION)
    return HTMLResponse(content=rendered, headers=APP_SHELL_HEADERS)


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)

    application = FastAPI(
        title="Procurement Intelligence UY API",
        version="0.1.0",
        docs_url="/docs",
        openapi_url="/openapi.json",
    )

    application.include_router(api_v1_router, prefix="/api/v1")
    if MARKETING_LANDING_V1_DIR.exists():
        @application.get("/", include_in_schema=False)
        @application.get("/index.html", include_in_schema=False)
        def landing_shell() -> HTMLResponse:
            return _render_shell(MARKETING_LANDING_V1_DIR / "index.html")

        @application.get("/access", include_in_schema=False)
        @application.get("/access/", include_in_schema=False)
        @application.get("/login", include_in_schema=False)
        @application.get("/login/", include_in_schema=False)
        @application.get("/access.html", include_in_schema=False)
        def access_shell() -> HTMLResponse:
            return _render_shell(MARKETING_LANDING_V1_DIR / "access.html")

        @application.get("/account", include_in_schema=False)
        @application.get("/account/", include_in_schema=False)
        @application.get("/account.html", include_in_schema=False)
        def account_shell() -> HTMLResponse:
            return _render_shell(MARKETING_LANDING_V1_DIR / "account.html")

        @application.get("/pricing", include_in_schema=False)
        @application.get("/pricing/", include_in_schema=False)
        @application.get("/plans", include_in_schema=False)
        @application.get("/plans/", include_in_schema=False)
        @application.get("/pricing.html", include_in_schema=False)
        def pricing_shell() -> HTMLResponse:
            return _render_shell(MARKETING_LANDING_V1_DIR / "pricing.html")

        @application.get("/help", include_in_schema=False)
        @application.get("/help/", include_in_schema=False)
        @application.get("/help.html", include_in_schema=False)
        def help_shell() -> HTMLResponse:
            return _render_shell(MARKETING_LANDING_V1_DIR / "help.html")

        @application.get("/favicon.ico", include_in_schema=False)
        def favicon() -> FileResponse:
            return FileResponse(MARKETING_LANDING_V1_DIR / "favicon.svg", media_type="image/svg+xml")

        application.mount(
            "/shell-assets",
            StaticFiles(directory=MARKETING_LANDING_V1_DIR, html=False),
            name="marketing-landing-v1-assets",
        )
    if WEB_DIR.exists():
        @application.get("/app", include_in_schema=False)
        @application.get("/app/", include_in_schema=False)
        @application.get("/app/index.html", include_in_schema=False)
        def app_shell() -> HTMLResponse:
            return _render_shell(WEB_DIR / "index.html")

        application.mount("/app", StaticFiles(directory=WEB_DIR, html=True), name="web")
    if WEB_V2_DIR.exists():
        @application.get("/app-v2", include_in_schema=False)
        @application.get("/app-v2/", include_in_schema=False)
        @application.get("/app-v2/index.html", include_in_schema=False)
        def app_shell_v2() -> HTMLResponse:
            return _render_shell(WEB_V2_DIR / "index.html")

        application.mount("/app-v2", StaticFiles(directory=WEB_V2_DIR, html=True), name="web-v2")
    if PRODUCT_WEB_DIR.exists():
        @application.get("/product", include_in_schema=False)
        @application.get("/product/", include_in_schema=False)
        @application.get("/product/index.html", include_in_schema=False)
        def product_shell() -> HTMLResponse:
            return _render_shell(PRODUCT_WEB_DIR / "index.html")

        application.mount("/product", StaticFiles(directory=PRODUCT_WEB_DIR, html=True), name="product-web")
    if PRODUCT_WEB_V2_DIR.exists():
        @application.get("/product-v2", include_in_schema=False)
        @application.get("/product-v2/", include_in_schema=False)
        @application.get("/product-v2/index.html", include_in_schema=False)
        def product_shell_v2() -> HTMLResponse:
            return _render_shell(PRODUCT_WEB_V2_DIR / "index.html")

        application.mount("/product-v2", StaticFiles(directory=PRODUCT_WEB_V2_DIR, html=True), name="product-web-v2")
    if GRAPH_WEB_V1_DIR.exists():
        @application.get("/graph-v1", include_in_schema=False)
        @application.get("/graph-v1/", include_in_schema=False)
        @application.get("/graph-v1/index.html", include_in_schema=False)
        def graph_shell_v1() -> HTMLResponse:
            return _render_shell(GRAPH_WEB_V1_DIR / "index.html")

        application.mount("/graph-v1", StaticFiles(directory=GRAPH_WEB_V1_DIR, html=True), name="graph-web-v1")
    if SUPPLIER_WEB_V2_DIR.exists():
        @application.get("/supplier-v2", include_in_schema=False)
        @application.get("/supplier-v2/", include_in_schema=False)
        @application.get("/supplier-v2/index.html", include_in_schema=False)
        def supplier_shell_v2() -> HTMLResponse:
            return _render_shell(SUPPLIER_WEB_V2_DIR / "index.html")

        application.mount("/supplier-v2", StaticFiles(directory=SUPPLIER_WEB_V2_DIR, html=True), name="supplier-web-v2")
    if AWARD_PRICE_BENCHMARK_LAB_V1_DIR.exists():
        @application.get("/award-price-benchmark-v1", include_in_schema=False)
        @application.get("/award-price-benchmark-v1/", include_in_schema=False)
        @application.get("/award-price-benchmark-v1/index.html", include_in_schema=False)
        def award_price_benchmark_shell_v1() -> HTMLResponse:
            return _render_shell(AWARD_PRICE_BENCHMARK_LAB_V1_DIR / "index.html")

        application.mount(
            "/award-price-benchmark-v1",
            StaticFiles(directory=AWARD_PRICE_BENCHMARK_LAB_V1_DIR, html=True),
            name="award-price-benchmark-web-v1",
        )
    if COMPETITOR_CONCENTRATION_LAB_V1_DIR.exists():
        @application.get("/competitor-concentration-v1", include_in_schema=False)
        @application.get("/competitor-concentration-v1/", include_in_schema=False)
        @application.get("/competitor-concentration-v1/index.html", include_in_schema=False)
        def competitor_concentration_shell_v1() -> HTMLResponse:
            return _render_shell(COMPETITOR_CONCENTRATION_LAB_V1_DIR / "index.html")

        application.mount(
            "/competitor-concentration-v1",
            StaticFiles(directory=COMPETITOR_CONCENTRATION_LAB_V1_DIR, html=True),
            name="competitor-concentration-web-v1",
        )
    if IMPORT_COST_ESTIMATOR_V1_DIR.exists():
        @application.get("/import-cost-estimator-v1", include_in_schema=False)
        @application.get("/import-cost-estimator-v1/", include_in_schema=False)
        @application.get("/import-cost-estimator-v1/index.html", include_in_schema=False)
        def import_cost_estimator_shell_v1() -> HTMLResponse:
            return _render_shell(IMPORT_COST_ESTIMATOR_V1_DIR / "index.html")

        application.mount(
            "/import-cost-estimator-v1",
            StaticFiles(directory=IMPORT_COST_ESTIMATOR_V1_DIR, html=True),
            name="import-cost-estimator-web-v1",
        )
    if PRICING_INTELLIGENCE_LAB_V1_DIR.exists():
        @application.get("/pricing-intelligence-v1", include_in_schema=False)
        @application.get("/pricing-intelligence-v1/", include_in_schema=False)
        @application.get("/pricing-intelligence-v1/index.html", include_in_schema=False)
        def pricing_intelligence_shell_v1() -> HTMLResponse:
            return _render_shell(PRICING_INTELLIGENCE_LAB_V1_DIR / "index.html")

        application.mount(
            "/pricing-intelligence-v1",
            StaticFiles(directory=PRICING_INTELLIGENCE_LAB_V1_DIR, html=True),
            name="pricing-intelligence-web-v1",
        )
    if RISK_RADAR_WEB_V2_DIR.exists():
        @application.get("/risk-radar-v2", include_in_schema=False)
        @application.get("/risk-radar-v2/", include_in_schema=False)
        @application.get("/risk-radar-v2/index.html", include_in_schema=False)
        def risk_radar_shell_v2() -> HTMLResponse:
            return _render_shell(RISK_RADAR_WEB_V2_DIR / "index.html")

        application.mount(
            "/risk-radar-v2",
            StaticFiles(directory=RISK_RADAR_WEB_V2_DIR, html=True),
            name="risk-radar-web-v2",
        )
    return application


app = create_app()
