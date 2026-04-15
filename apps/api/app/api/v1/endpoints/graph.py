from fastapi import APIRouter, Depends, Query

from app.dependencies.graph import get_graph_query_service
from app.schemas.graph import ProcurementGraphResponse
from app.services.graph import GraphQueryService

router = APIRouter(prefix="/graph")


@router.get("/procurement", response_model=ProcurementGraphResponse)
def get_procurement_graph(
    ocid: str | None = Query(default=None),
    tender_id: str | None = Query(default=None),
    supplier_rut: str | None = Query(default=None),
    org_id: str | None = Query(default=None),
    focus_node_id: str | None = Query(default=None),
    limit: int = Query(default=30, ge=1, le=100),
    depth: int = Query(default=1, ge=1, le=2),
    radius: int = Query(default=1, ge=1, le=2),
    service: GraphQueryService = Depends(get_graph_query_service),
) -> ProcurementGraphResponse:
    return service.get_procurement_graph(
        ocid=ocid,
        tender_id=tender_id,
        supplier_rut=supplier_rut,
        org_id=org_id,
        focus_node_id=focus_node_id,
        limit=limit,
        depth=depth,
        radius=radius,
    )
