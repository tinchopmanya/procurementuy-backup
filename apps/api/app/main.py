from fastapi import FastAPI

from app.api.v1.router import router as api_v1_router
from app.core.logging import configure_logging
from procurement_utils.settings import get_settings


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
    return application


app = create_app()

