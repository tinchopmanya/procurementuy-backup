from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response

from app.dependencies.document import get_document_query_service
from app.dependencies.document_text import get_document_text_query_service
from app.dependencies.fact import get_fact_query_service
from app.schemas.document import DocumentMetadataResponse
from app.schemas.document_text import DocumentTextResponse
from app.schemas.fact import ExtractedFactsResponse
from app.services.document import DocumentQueryService
from app.services.document_text import DocumentTextQueryService
from app.services.fact import FactQueryService

router = APIRouter()


@router.get("/documents/{document_id}", response_model=DocumentMetadataResponse)
def get_document(
    document_id: str,
    service: DocumentQueryService = Depends(get_document_query_service),
) -> DocumentMetadataResponse:
    try:
        return service.get_document(document_id)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc


@router.get("/documents/{document_id}/download")
def download_document(
    document_id: str,
    service: DocumentQueryService = Depends(get_document_query_service),
) -> Response:
    try:
        metadata, body = service.get_document_bytes(document_id)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc

    disposition = "inline" if (metadata.mime_type or "").startswith("application/pdf") else "attachment"
    return Response(
        content=body,
        media_type=metadata.mime_type or "application/octet-stream",
        headers={"Content-Disposition": f'{disposition}; filename="{metadata.file_name}"'},
    )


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
