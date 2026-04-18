from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.dependencies.product import get_product_alert_service, get_product_tender_query_service
from app.dependencies.workspace import get_product_workspace_context
from app.schemas.product import (
    ProductAlertPreviewRequest,
    ProductAlertPreviewResponse,
    ProductAlertProfileCreateRequest,
    ProductAlertProfileItem,
    ProductAlertProfileListResponse,
    ProductAwardPriceBenchmarkResponse,
    ProductDocumentAskResponse,
    ProductDocumentQuestionRequest,
    ProductDocumentSummaryResponse,
    ProductFilterOptionsResponse,
    ProductCompetitorConcentrationResponse,
    ProductImportCostEstimatorResponse,
    ProductIntelligenceOverviewResponse,
    ProductPricingIntelligenceResponse,
    ProductRiskRadarResponse,
    ProductSupplierProfileResponse,
    ProductTaxonomyTreeResponse,
    ProductTenderDetailResponse,
    ProductTenderListQuery,
    ProductTenderListResponse,
    ProductWatchItem,
    ProductWatchCreateRequest,
    ProductWatchListResponse,
)
from app.services.product_alerts import ProductAlertService
from app.services.product import ProductTenderQueryService
from app.services.workspace import WorkspaceContext

router = APIRouter(prefix="/product")


@router.get("/tenders", response_model=ProductTenderListResponse)
def list_product_tenders(
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    org_id: str | None = Query(default=None),
    procurement_type: str | None = Query(default=None),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    q: str | None = Query(default=None),
    workspace_context: WorkspaceContext = Depends(get_product_workspace_context),
    service: ProductTenderQueryService = Depends(get_product_tender_query_service),
) -> ProductTenderListResponse:
    query = ProductTenderListQuery(
        page=page,
        per_page=per_page,
        org_id=org_id,
        procurement_type=procurement_type,
        date_from=date_from,
        date_to=date_to,
        status=status_filter,
        q=q,
    )
    return service.list_tenders(query=query, workspace_context=workspace_context)


@router.get("/tenders/{tender_id}", response_model=ProductTenderDetailResponse)
def get_product_tender(
    tender_id: str,
    workspace_context: WorkspaceContext = Depends(get_product_workspace_context),
    service: ProductTenderQueryService = Depends(get_product_tender_query_service),
) -> ProductTenderDetailResponse:
    try:
        return service.get_tender(tender_id, workspace_context=workspace_context)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc


@router.get("/documents/{document_id}/summary", response_model=ProductDocumentSummaryResponse)
def get_product_document_summary(
    document_id: str,
    workspace_context: WorkspaceContext = Depends(get_product_workspace_context),
    service: ProductTenderQueryService = Depends(get_product_tender_query_service),
) -> ProductDocumentSummaryResponse:
    try:
        return service.get_document_summary(document_id, workspace_context=workspace_context)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc


@router.post("/documents/{document_id}/ask", response_model=ProductDocumentAskResponse)
def ask_product_document(
    document_id: str,
    request: ProductDocumentQuestionRequest,
    workspace_context: WorkspaceContext = Depends(get_product_workspace_context),
    service: ProductTenderQueryService = Depends(get_product_tender_query_service),
) -> ProductDocumentAskResponse:
    try:
        return service.ask_document(document_id, request.question, workspace_context=workspace_context)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc


@router.get("/filters/options", response_model=ProductFilterOptionsResponse)
def get_product_filter_options(
    workspace_context: WorkspaceContext = Depends(get_product_workspace_context),
    service: ProductTenderQueryService = Depends(get_product_tender_query_service),
) -> ProductFilterOptionsResponse:
    return service.get_filter_options(workspace_context=workspace_context)


@router.get("/suppliers/{rut}/profile", response_model=ProductSupplierProfileResponse)
def get_product_supplier_profile(
    rut: str,
    workspace_context: WorkspaceContext = Depends(get_product_workspace_context),
    service: ProductTenderQueryService = Depends(get_product_tender_query_service),
) -> ProductSupplierProfileResponse:
    try:
        return service.get_supplier_profile(rut, workspace_context=workspace_context)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc


@router.get("/award-price-benchmark", response_model=ProductAwardPriceBenchmarkResponse)
def get_product_award_price_benchmark(
    tender_id: str = Query(min_length=1),
    organization_name: str | None = Query(default=None),
    window_months: int = Query(default=24, ge=1, le=60),
    supplier_tax_id: str | None = Query(default=None),
    comparison_key: str | None = Query(default=None),
    workspace_context: WorkspaceContext = Depends(get_product_workspace_context),
    service: ProductTenderQueryService = Depends(get_product_tender_query_service),
) -> ProductAwardPriceBenchmarkResponse:
    try:
        return service.get_award_price_benchmark(
            tender_id,
            workspace_context=workspace_context,
            organization_name=organization_name,
            window_months=window_months,
            supplier_tax_id=supplier_tax_id,
            comparison_key=comparison_key,
        )
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc


@router.get("/import-cost-estimator", response_model=ProductImportCostEstimatorResponse)
def get_product_import_cost_estimator(
    tender_id: str = Query(min_length=1),
    workspace_context: WorkspaceContext = Depends(get_product_workspace_context),
    service: ProductTenderQueryService = Depends(get_product_tender_query_service),
) -> ProductImportCostEstimatorResponse:
    try:
        return service.get_import_cost_estimator(
            tender_id,
            workspace_context=workspace_context,
        )
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc


@router.get("/pricing-intelligence", response_model=ProductPricingIntelligenceResponse)
def get_product_pricing_intelligence(
    tender_id: str = Query(min_length=1),
    organization_name: str | None = Query(default=None),
    window_months: int = Query(default=24, ge=1, le=60),
    workspace_context: WorkspaceContext = Depends(get_product_workspace_context),
    service: ProductTenderQueryService = Depends(get_product_tender_query_service),
) -> ProductPricingIntelligenceResponse:
    try:
        return service.get_pricing_intelligence(
            tender_id,
            workspace_context=workspace_context,
            organization_name=organization_name,
            window_months=window_months,
        )
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc


@router.get("/risk-radar", response_model=ProductRiskRadarResponse)
def get_product_risk_radar(
    tender_id: str = Query(min_length=1),
    workspace_context: WorkspaceContext = Depends(get_product_workspace_context),
    service: ProductTenderQueryService = Depends(get_product_tender_query_service),
) -> ProductRiskRadarResponse:
    try:
        return service.get_risk_radar(tender_id, workspace_context=workspace_context)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc


@router.get("/competitor-concentration", response_model=ProductCompetitorConcentrationResponse)
def get_product_competitor_concentration(
    tender_id: str = Query(min_length=1),
    organization_name: str | None = Query(default=None),
    window_months: int = Query(default=24, ge=1, le=60),
    workspace_context: WorkspaceContext = Depends(get_product_workspace_context),
    service: ProductTenderQueryService = Depends(get_product_tender_query_service),
) -> ProductCompetitorConcentrationResponse:
    try:
        return service.get_competitor_concentration(
            tender_id,
            workspace_context=workspace_context,
            organization_name=organization_name,
            window_months=window_months,
        )
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc


@router.get("/intelligence-overview", response_model=ProductIntelligenceOverviewResponse)
def get_product_intelligence_overview(
    tender_id: str = Query(min_length=1),
    organization_name: str | None = Query(default=None),
    window_months: int = Query(default=24, ge=1, le=60),
    workspace_context: WorkspaceContext = Depends(get_product_workspace_context),
    service: ProductTenderQueryService = Depends(get_product_tender_query_service),
) -> ProductIntelligenceOverviewResponse:
    try:
        return service.get_intelligence_overview(
            tender_id,
            workspace_context=workspace_context,
            organization_name=organization_name,
            window_months=window_months,
        )
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc


@router.get("/taxonomies/{taxonomy_type}/tree", response_model=ProductTaxonomyTreeResponse)
def get_product_taxonomy_tree(
    taxonomy_type: str,
    workspace_context: WorkspaceContext = Depends(get_product_workspace_context),
    service: ProductTenderQueryService = Depends(get_product_tender_query_service),
) -> ProductTaxonomyTreeResponse:
    try:
        return service.get_taxonomy_tree(taxonomy_type, workspace_context=workspace_context)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc


@router.get("/alerts/profiles", response_model=ProductAlertProfileListResponse)
def list_product_alert_profiles(
    workspace_context: WorkspaceContext = Depends(get_product_workspace_context),
    service: ProductAlertService = Depends(get_product_alert_service),
) -> ProductAlertProfileListResponse:
    return service.list_alert_profiles(workspace_context=workspace_context)


@router.post("/alerts/profiles", response_model=ProductAlertProfileItem, status_code=status.HTTP_201_CREATED)
def create_product_alert_profile(
    request: ProductAlertProfileCreateRequest,
    workspace_context: WorkspaceContext = Depends(get_product_workspace_context),
    service: ProductAlertService = Depends(get_product_alert_service),
):
    return service.create_alert_profile(request=request, workspace_context=workspace_context)


@router.delete("/alerts/profiles/{alert_profile_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product_alert_profile(
    alert_profile_id: str,
    workspace_context: WorkspaceContext = Depends(get_product_workspace_context),
    service: ProductAlertService = Depends(get_product_alert_service),
) -> Response:
    try:
        service.delete_alert_profile(alert_profile_id, workspace_context=workspace_context)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/watches", response_model=ProductWatchListResponse)
def list_product_watches(
    workspace_context: WorkspaceContext = Depends(get_product_workspace_context),
    service: ProductAlertService = Depends(get_product_alert_service),
) -> ProductWatchListResponse:
    return service.list_watches(workspace_context=workspace_context)


@router.post("/watches", response_model=ProductWatchItem, status_code=status.HTTP_201_CREATED)
def create_product_watch(
    request: ProductWatchCreateRequest,
    workspace_context: WorkspaceContext = Depends(get_product_workspace_context),
    service: ProductAlertService = Depends(get_product_alert_service),
):
    try:
        return service.create_watch(request=request, workspace_context=workspace_context)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc


@router.delete("/watches/{watch_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product_watch(
    watch_id: str,
    workspace_context: WorkspaceContext = Depends(get_product_workspace_context),
    service: ProductAlertService = Depends(get_product_alert_service),
) -> Response:
    try:
        service.delete_watch(watch_id, workspace_context=workspace_context)
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/alerts/preview", response_model=ProductAlertPreviewResponse)
def preview_product_alerts(
    request: ProductAlertPreviewRequest,
    workspace_context: WorkspaceContext = Depends(get_product_workspace_context),
    service: ProductAlertService = Depends(get_product_alert_service),
) -> ProductAlertPreviewResponse:
    return service.preview_alerts(request=request, workspace_context=workspace_context)
