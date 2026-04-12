from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.api.v1.router import router as api_v1_router
from app.core.logging import configure_logging
from app.core.ui import APP_SHELL_HEADERS, APP_VERSION
from procurement_utils.settings import get_settings


WEB_DIR = Path(__file__).resolve().parents[2] / "web"


def _render_app_shell() -> HTMLResponse:
    index_path = WEB_DIR / "index.html"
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
    if WEB_DIR.exists():
        @application.get("/app", include_in_schema=False)
        @application.get("/app/", include_in_schema=False)
        @application.get("/app/index.html", include_in_schema=False)
        def app_shell() -> HTMLResponse:
            return _render_app_shell()

        application.mount("/app", StaticFiles(directory=WEB_DIR, html=True), name="web")
    return application


app = create_app()
