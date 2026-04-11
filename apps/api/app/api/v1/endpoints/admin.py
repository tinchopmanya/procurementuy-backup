from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.dependencies.admin import get_operations_summary_service
from app.schemas.admin import (
    DownloadsBySourceResponse,
    DownloadsByTypeResponse,
    OperationsIssuesResponse,
    OperationsSummaryResponse,
    PipelineFunnelResponse,
    RecentDownloadsResponse,
    TenderLineageResponse,
)
from app.services.admin import OperationsSummaryService

router = APIRouter(prefix="/admin")


@router.get("/operations/summary", response_model=OperationsSummaryResponse)
def get_operations_summary(
    run_limit: int = Query(default=10, ge=1, le=50),
    service: OperationsSummaryService = Depends(get_operations_summary_service),
) -> OperationsSummaryResponse:
    return service.get_summary(run_limit=run_limit)


@router.get("/downloads/recent", response_model=RecentDownloadsResponse)
def get_recent_downloads(
    limit: int = Query(default=50, ge=1, le=200),
    run_limit: int = Query(default=20, ge=1, le=50),
    service: OperationsSummaryService = Depends(get_operations_summary_service),
) -> RecentDownloadsResponse:
    return service.get_recent_downloads(limit=limit, run_limit=run_limit)


@router.get("/downloads/by-source", response_model=DownloadsBySourceResponse)
def get_downloads_by_source(
    run_limit: int = Query(default=20, ge=1, le=50),
    service: OperationsSummaryService = Depends(get_operations_summary_service),
) -> DownloadsBySourceResponse:
    return service.get_downloads_by_source(run_limit=run_limit)


@router.get("/downloads/by-type", response_model=DownloadsByTypeResponse)
def get_downloads_by_type(
    run_limit: int = Query(default=20, ge=1, le=50),
    service: OperationsSummaryService = Depends(get_operations_summary_service),
) -> DownloadsByTypeResponse:
    return service.get_downloads_by_type(run_limit=run_limit)


@router.get("/pipeline/funnel", response_model=PipelineFunnelResponse)
def get_pipeline_funnel(
    service: OperationsSummaryService = Depends(get_operations_summary_service),
) -> PipelineFunnelResponse:
    return service.get_funnel()


@router.get("/issues", response_model=OperationsIssuesResponse)
def get_issues(
    limit: int = Query(default=10, ge=1, le=50),
    run_limit: int = Query(default=20, ge=1, le=50),
    service: OperationsSummaryService = Depends(get_operations_summary_service),
) -> OperationsIssuesResponse:
    return service.get_issues(limit=limit, run_limit=run_limit)


@router.get("/tenders/{tender_id}/lineage", response_model=TenderLineageResponse)
def get_tender_lineage(
    tender_id: str,
    service: OperationsSummaryService = Depends(get_operations_summary_service),
) -> TenderLineageResponse:
    try:
        return service.get_tender_lineage(tender_id)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc
