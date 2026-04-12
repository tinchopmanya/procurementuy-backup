from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.dependencies.discovery import get_discovery_governance_service, get_download_queue_execution_service
from app.schemas.discovery import (
    DatasetCatalogItem,
    DatasetCatalogResponse,
    DiscoveryActionResponse,
    DownloadExecutionResponse,
    DownloadHistoryResponse,
    DownloadQueueItem,
    DownloadQueueResponse,
    IngestionSourcesResponse,
)
from app.services.discovery import DiscoveryGovernanceService
from worker.download_queue import DownloadQueueExecutionService

router = APIRouter()


@router.get("/discovery/catalog", response_model=DatasetCatalogResponse)
def get_discovery_catalog(
    service: DiscoveryGovernanceService = Depends(get_discovery_governance_service),
) -> DatasetCatalogResponse:
    return service.get_catalog()


@router.get("/discovery/catalog/{dataset_id}", response_model=DatasetCatalogItem)
def get_discovery_catalog_item(
    dataset_id: str,
    service: DiscoveryGovernanceService = Depends(get_discovery_governance_service),
) -> DatasetCatalogItem:
    try:
        return service.get_catalog_item(dataset_id)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc


@router.post("/discovery/score/recalculate", response_model=DiscoveryActionResponse)
def recalculate_discovery_scores(
    service: DiscoveryGovernanceService = Depends(get_discovery_governance_service),
) -> DiscoveryActionResponse:
    return service.recalculate_scores()


@router.get("/downloads/queue", response_model=DownloadQueueResponse)
def get_download_queue(
    service: DiscoveryGovernanceService = Depends(get_discovery_governance_service),
) -> DownloadQueueResponse:
    return service.get_download_queue()


@router.get("/downloads/history", response_model=DownloadHistoryResponse)
def get_download_history(
    limit: int = Query(default=50, ge=1, le=200),
    service: DiscoveryGovernanceService = Depends(get_discovery_governance_service),
) -> DownloadHistoryResponse:
    return service.get_download_history(limit=limit)


@router.get("/downloads/runs", response_model=DownloadHistoryResponse)
def get_download_runs(
    limit: int = Query(default=50, ge=1, le=200),
    service: DiscoveryGovernanceService = Depends(get_discovery_governance_service),
) -> DownloadHistoryResponse:
    return service.get_download_runs(limit=limit)


@router.post("/downloads/queue/execute", response_model=DownloadExecutionResponse)
def execute_download_queue(
    limit: int = Query(default=10, ge=1, le=100),
    worker_name: str = Query(default="api_execute_download_queue"),
    executor: DownloadQueueExecutionService = Depends(get_download_queue_execution_service),
) -> DownloadExecutionResponse:
    result = executor.run(limit=limit, worker_name=worker_name)
    return DownloadExecutionResponse(
        status="ok",
        claimed=result.claimed,
        executed=result.executed,
        completed=result.completed,
        failed=result.failed,
        blocked=result.blocked,
        deferred=result.deferred,
        partial=result.partial,
        skipped=result.skipped,
        run_ids=[item for item in (result.run_ids or [])],
    )


@router.post("/downloads/{decision_id}/retry", response_model=DownloadQueueItem)
def retry_download_decision(
    decision_id: str,
    service: DiscoveryGovernanceService = Depends(get_discovery_governance_service),
) -> DownloadQueueItem:
    try:
        return service.retry_download_decision(decision_id)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/downloads/{decision_id}/override", response_model=DownloadQueueItem)
def override_download_decision(
    decision_id: str,
    decision: str = Query(..., min_length=1),
    reason: str = Query(..., min_length=1),
    service: DiscoveryGovernanceService = Depends(get_discovery_governance_service),
) -> DownloadQueueItem:
    try:
        return service.override_download_decision(decision_id, decision_value=decision, reason=reason)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/downloads/rejected", response_model=DownloadQueueResponse)
def get_rejected_downloads(
    service: DiscoveryGovernanceService = Depends(get_discovery_governance_service),
) -> DownloadQueueResponse:
    return service.get_download_rejected()


@router.get("/ingestion/sources", response_model=IngestionSourcesResponse)
def get_ingestion_sources(
    service: DiscoveryGovernanceService = Depends(get_discovery_governance_service),
) -> IngestionSourcesResponse:
    return service.get_ingestion_sources()
