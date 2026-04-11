from fastapi import APIRouter, Depends, Query

from app.dependencies.admin import get_operations_summary_service
from app.schemas.admin import OperationsSummaryResponse
from app.services.admin import OperationsSummaryService

router = APIRouter(prefix="/admin")


@router.get("/operations/summary", response_model=OperationsSummaryResponse)
def get_operations_summary(
    run_limit: int = Query(default=10, ge=1, le=20),
    service: OperationsSummaryService = Depends(get_operations_summary_service),
) -> OperationsSummaryResponse:
    return service.get_summary(run_limit=run_limit)
