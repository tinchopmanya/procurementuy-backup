from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.dependencies.observable_intelligence import get_institutional_observable_intelligence_service
from app.schemas.observable_intelligence import ObservableIntelligenceAdapterPreview
from app.services.observable_intelligence_institutional import InstitutionalObservableIntelligenceService

router = APIRouter(prefix="/internal/observable-intelligence")


@router.get("/tcr-overview", response_model=ObservableIntelligenceAdapterPreview)
def get_tcr_observable_intelligence_overview(
    organization_name: str | None = Query(default=None),
    tender_id: str | None = Query(default=None),
    limit: int = Query(default=5, ge=1, le=10),
    service: InstitutionalObservableIntelligenceService = Depends(get_institutional_observable_intelligence_service),
) -> ObservableIntelligenceAdapterPreview:
    if not organization_name and not tender_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="organization_name or tender_id is required",
        )
    try:
        return service.get_tcr_overview(
            organization_name=organization_name,
            tender_id_or_external_id=tender_id,
            limit=limit,
        )
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"status": "error", "service": "postgres", "detail": str(exc)},
        ) from exc
