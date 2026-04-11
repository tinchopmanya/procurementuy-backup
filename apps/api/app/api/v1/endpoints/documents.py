from fastapi import APIRouter, Depends, HTTPException, status

from app.dependencies.fact import get_fact_query_service
from app.dependencies.document_text import get_document_text_query_service
from app.schemas.fact import ExtractedFactsResponse
from app.schemas.document_text import DocumentTextResponse
from app.services.fact import FactQueryService
from app.services.document_text import DocumentTextQueryService

router = APIRouter()


@router.get("/documents/{document_id}/text", response_model=DocumentTextResponse)
def get_document_text(
    document_id: str,
    service: DocumentTextQueryService = Depends(get_document_text_query_service),
) -> DocumentTextResponse:
    try:
        return service.get_document_text(document_id)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc


@router.get("/documents/{document_id}/facts", response_model=ExtractedFactsResponse)
def get_document_facts(
    document_id: str,
    service: FactQueryService = Depends(get_fact_query_service),
) -> ExtractedFactsResponse:
    try:
        items = service.list_document_facts(document_id)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc

    return ExtractedFactsResponse(items=items)
