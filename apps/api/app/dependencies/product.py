from app.services.product import ProductTenderQueryService
from app.services.product_alerts import ProductAlertService
from procurement_db.session import db_session_manager


def get_product_tender_query_service() -> ProductTenderQueryService:
    return ProductTenderQueryService(db_session_manager)


def get_product_alert_service() -> ProductAlertService:
    return ProductAlertService(db_session_manager)
