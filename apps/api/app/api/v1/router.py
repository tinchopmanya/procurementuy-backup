from fastapi import APIRouter

from app.api.v1.endpoints.admin import router as admin_router
from app.api.v1.endpoints.alerts import router as alerts_router
from app.api.v1.endpoints.discovery import router as discovery_router
from app.api.v1.endpoints.documents import router as documents_router
from app.api.v1.endpoints.graph import router as graph_router
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.internal import router as internal_router
from app.api.v1.endpoints.product import router as product_router
from app.api.v1.endpoints.suppliers import router as suppliers_router
from app.api.v1.endpoints.tasks import router as tasks_router
from app.api.v1.endpoints.tenders import router as tenders_router

router = APIRouter()
router.include_router(admin_router, tags=["admin"])
router.include_router(alerts_router, tags=["alerts"])
router.include_router(discovery_router, tags=["discovery"])
router.include_router(graph_router, tags=["graph"])
router.include_router(health_router, tags=["health"])
router.include_router(internal_router, tags=["internal"])
router.include_router(product_router, tags=["product"])
router.include_router(suppliers_router, tags=["suppliers"])
router.include_router(tasks_router, tags=["tasks"])
router.include_router(tenders_router, tags=["tenders"])
router.include_router(documents_router, tags=["documents"])
