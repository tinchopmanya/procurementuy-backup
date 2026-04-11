from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.v1.router import router as api_v1_router
from app.core.logging import configure_logging
from procurement_utils.settings import get_settings


WEB_DIR = Path(__file__).resolve().parents[2] / "web"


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
        application.mount("/app", StaticFiles(directory=WEB_DIR, html=True), name="web")
    return application


app = create_app()
