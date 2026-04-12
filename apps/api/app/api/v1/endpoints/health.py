from fastapi import APIRouter, Depends, HTTPException, status

from app.core.ui import APP_VERSION
from app.dependencies.health import get_db_health_service, get_neo4j_health_service
from app.schemas.health import BasicHealthResponse, DependencyHealthResponse, UiVersionResponse
from app.services.health import DatabaseHealthService, Neo4jHealthService

router = APIRouter()


@router.get("/health", response_model=BasicHealthResponse)
def health() -> BasicHealthResponse:
    return BasicHealthResponse(status="ok", service="api")


@router.get("/health/ui-version", response_model=UiVersionResponse)
def health_ui_version() -> UiVersionResponse:
    return UiVersionResponse(status="ok", service="ui", version=APP_VERSION)


@router.get("/health/db", response_model=DependencyHealthResponse)
def health_db(
    service: DatabaseHealthService = Depends(get_db_health_service),
) -> DependencyHealthResponse:
    try:
        latency_ms = service.check()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc

    return DependencyHealthResponse(status="ok", service="postgres", latency_ms=latency_ms)


@router.get("/health/neo4j", response_model=DependencyHealthResponse)
def health_neo4j(
    service: Neo4jHealthService = Depends(get_neo4j_health_service),
) -> DependencyHealthResponse:
    try:
        latency_ms = service.check()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"status": "error", "service": "neo4j", "detail": str(exc)},
        ) from exc

    return DependencyHealthResponse(status="ok", service="neo4j", latency_ms=latency_ms)
