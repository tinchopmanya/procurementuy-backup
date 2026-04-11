from fastapi import APIRouter, Depends, Query

from app.dependencies.alert import get_alert_query_service
from app.schemas.alert import AlertsResponse
from app.services.alert import AlertQueryService

router = APIRouter()


@router.get("/alerts", response_model=AlertsResponse)
def list_alerts(
    limit: int = Query(default=100, ge=1, le=200),
    service: AlertQueryService = Depends(get_alert_query_service),
) -> AlertsResponse:
    return AlertsResponse(items=service.list_alerts(limit=limit))
