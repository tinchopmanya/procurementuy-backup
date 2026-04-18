from app.services.identity import EntityResolutionService
from app.services.enrichment_sync import ProcurementEnrichmentSyncService
from app.services.supplier import SupplierQueryService
from procurement_db.session import db_session_manager


def get_supplier_query_service() -> SupplierQueryService:
    return SupplierQueryService(db_session_manager)


def get_entity_resolution_service() -> EntityResolutionService:
    return EntityResolutionService(db_session_manager)


def get_procurement_enrichment_sync_service() -> ProcurementEnrichmentSyncService:
    return ProcurementEnrichmentSyncService(db_session_manager)
