from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.dependencies.fact import get_fact_query_service
from app.dependencies.score import get_tender_score_query_service
from app.dependencies.tender import get_tender_query_service
from app.schemas.fact import ExtractedFactsResponse
from app.schemas.score import TenderScoreResponse
from app.schemas.tender import TenderDocumentsResponse, TenderEnrichmentResponse, TenderListResponse
from app.services.fact import FactQueryService
from app.services.score import TenderScoreQueryService
from app.services.tender import TenderQueryService
from app.services.supplier import get_tender_enrichment

router = APIRouter()


@router.get("/tenders", response_model=TenderListResponse)
def list_tenders(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=5000),
    order: str = Query(default="published_desc"),
    service: TenderQueryService = Depends(get_tender_query_service),
) -> TenderListResponse:
    return TenderListResponse(items=service.list_tenders(limit=limit, offset=offset, order=order))


@router.get("/tenders/{tender_id}/documents", response_model=TenderDocumentsResponse)
def list_tender_documents(
    tender_id: str,
    service: TenderQueryService = Depends(get_tender_query_service),
) -> TenderDocumentsResponse:
    try:
        items = service.list_tender_documents(tender_id)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc

    return TenderDocumentsResponse(items=items)


@router.get("/tenders/{tender_id}/facts", response_model=ExtractedFactsResponse)
def list_tender_facts(
    tender_id: str,
    service: FactQueryService = Depends(get_fact_query_service),
) -> ExtractedFactsResponse:
    try:
        items = service.list_tender_facts(tender_id)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc

    return ExtractedFactsResponse(items=items)


@router.get("/tenders/{tender_id}/score", response_model=TenderScoreResponse)
def get_tender_score(
    tender_id: str,
    service: TenderScoreQueryService = Depends(get_tender_score_query_service),
) -> TenderScoreResponse:
    try:
        return service.get_tender_score(tender_id)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc


@router.get("/tenders/{tender_id}/enrichment", response_model=TenderEnrichmentResponse)
def get_tender_enrichment_view(
    tender_id: str,
    service: TenderQueryService = Depends(get_tender_query_service),
) -> TenderEnrichmentResponse:
    try:
        return get_tender_enrichment(service._session_manager, tender_id)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc
