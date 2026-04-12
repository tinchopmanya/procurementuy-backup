from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.dependencies.supplier import get_procurement_enrichment_sync_service, get_supplier_query_service
from app.schemas.supplier import EnrichmentSyncResponse, SupplierAwardsResponse, SupplierDetailResponse, SupplierListResponse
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


@router.get("/suppliers/{tax_id}", response_model=SupplierDetailResponse)
def get_supplier(
    tax_id: str,
    service: SupplierQueryService = Depends(get_supplier_query_service),
) -> SupplierDetailResponse:
    try:
        return service.get_supplier(tax_id)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc


@router.get("/suppliers/{tax_id}/awards", response_model=SupplierAwardsResponse)
def list_supplier_awards(
    tax_id: str,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0, le=10000),
    service: SupplierQueryService = Depends(get_supplier_query_service),
) -> SupplierAwardsResponse:
    return SupplierAwardsResponse(items=service.list_supplier_awards(tax_id, limit=limit, offset=offset))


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
