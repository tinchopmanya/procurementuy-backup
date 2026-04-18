from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.dependencies.supplier import (
    get_entity_resolution_service,
    get_procurement_enrichment_sync_service,
    get_supplier_query_service,
)
from app.schemas.supplier import (
    EnrichmentSyncResponse,
    EntityDetailResponse,
    SupplierAwardsResponse,
    SupplierDetailResponse,
    SupplierListResponse,
    SupplierLookupCandidateItem,
)
from app.services.identity import EntityResolutionService, IdentifierNormalizationError
from app.services.enrichment_sync import ProcurementEnrichmentSyncService
from app.services.supplier import SupplierQueryService

router = APIRouter()


def _sync_response(result) -> EnrichmentSyncResponse:
    return EnrichmentSyncResponse(
        source_code=result.source_code,
        status=result.status,
        records_seen=result.records_seen,
        records_written=result.records_written,
        metadata=result.metadata,
    )


@router.get("/suppliers", response_model=SupplierListResponse)
def list_suppliers(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=5000),
    search: str | None = Query(default=None),
    service: SupplierQueryService = Depends(get_supplier_query_service),
) -> SupplierListResponse:
    return SupplierListResponse(items=service.list_suppliers(limit=limit, offset=offset, search=search))


def _lookup_detail(*, status_value: str, raw_value: str, normalized_value: str | None, candidates) -> dict:
    return {
        "status": status_value,
        "scheme_code": "rut_uy",
        "raw_value": raw_value,
        "normalized_value": normalized_value,
        "candidates": [
            SupplierLookupCandidateItem(
                entity_id=candidate.entity_id,
                canonical_name=candidate.canonical_name,
                normalized_name=candidate.normalized_name,
                identifier_id=candidate.identifier_id,
                scheme_code=candidate.scheme_code,
                normalized_value=candidate.normalized_value,
                is_primary=candidate.is_primary,
                review_status=candidate.review_status,
            ).model_dump()
            for candidate in candidates
        ],
    }


@router.get("/entities/{entity_id}", response_model=EntityDetailResponse)
def get_entity(
    entity_id: str,
    service: SupplierQueryService = Depends(get_supplier_query_service),
) -> EntityDetailResponse:
    try:
        return service.get_entity(entity_id)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc


@router.get("/suppliers/by-rut/{rut}", response_model=SupplierDetailResponse)
def get_supplier_by_rut(
    rut: str,
    service: SupplierQueryService = Depends(get_supplier_query_service),
    resolver: EntityResolutionService = Depends(get_entity_resolution_service),
) -> SupplierDetailResponse:
    try:
        resolution = resolver.resolve_exact("rut_uy", rut)
    except IdentifierNormalizationError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=_lookup_detail(status_value="not_found", raw_value=rut, normalized_value=None, candidates=[]),
        )
    if resolution.status != "exact" or resolution.entity_id is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=_lookup_detail(
                status_value=resolution.status,
                raw_value=rut,
                normalized_value=resolution.normalized_value,
                candidates=resolution.candidates,
            ),
        )
    try:
        return service.get_supplier_by_entity_id(resolution.entity_id)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc


@router.get("/suppliers/{supplier_view_id}", response_model=SupplierDetailResponse)
def get_supplier(
    supplier_view_id: str,
    service: SupplierQueryService = Depends(get_supplier_query_service),
) -> SupplierDetailResponse:
    try:
        return service.get_supplier_by_entity_id(supplier_view_id)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc


@router.get("/suppliers/{supplier_view_id}/awards", response_model=SupplierAwardsResponse)
def list_supplier_awards(
    supplier_view_id: str,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0, le=10000),
    service: SupplierQueryService = Depends(get_supplier_query_service),
) -> SupplierAwardsResponse:
    try:
        return SupplierAwardsResponse(items=service.list_supplier_awards_by_entity_id(supplier_view_id, limit=limit, offset=offset))
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc


@router.post("/admin/enrichment/rupe/sync", response_model=EnrichmentSyncResponse)
def sync_rupe(
    limit: int | None = Query(default=None, ge=1, le=50000),
    service: ProcurementEnrichmentSyncService = Depends(get_procurement_enrichment_sync_service),
) -> EnrichmentSyncResponse:
    return _sync_response(service.sync_rupe_snapshot(limit=limit))


@router.post("/admin/enrichment/dgi/sync", response_model=EnrichmentSyncResponse)
def sync_dgi(
    tax_id: str | None = Query(default=None),
    limit: int = Query(default=10, ge=1, le=100),
    force: bool = Query(default=False),
    service: ProcurementEnrichmentSyncService = Depends(get_procurement_enrichment_sync_service),
) -> EnrichmentSyncResponse:
    tax_ids = [tax_id] if tax_id else None
    return _sync_response(service.sync_dgi_certificate_status(tax_ids=tax_ids, limit=limit, force=force))


@router.post("/admin/enrichment/bcu/sync", response_model=EnrichmentSyncResponse)
def sync_bcu(
    service: ProcurementEnrichmentSyncService = Depends(get_procurement_enrichment_sync_service),
) -> EnrichmentSyncResponse:
    return _sync_response(service.sync_bcu_fx_rates())


@router.post("/admin/enrichment/tcr/sync", response_model=EnrichmentSyncResponse)
def sync_tcr(
    query: str | None = Query(default=None),
    limit_per_query: int = Query(default=20, ge=1, le=50),
    service: ProcurementEnrichmentSyncService = Depends(get_procurement_enrichment_sync_service),
) -> EnrichmentSyncResponse:
    queries = [query] if query else None
    return _sync_response(service.sync_tcr_resolutions(queries=queries, limit_per_query=limit_per_query))


@router.post("/admin/enrichment/awards-history/sync", response_model=EnrichmentSyncResponse)
def sync_awards_history(
    year: int | None = Query(default=None, ge=2002, le=2100),
    limit_files: int | None = Query(default=None, ge=1, le=24),
    service: ProcurementEnrichmentSyncService = Depends(get_procurement_enrichment_sync_service),
) -> EnrichmentSyncResponse:
    years = [year] if year is not None else None
    return _sync_response(service.sync_arce_awards_history(years=years, limit_files=limit_files))
