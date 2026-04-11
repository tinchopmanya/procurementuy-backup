from app.services.alert import AlertQueryService
from procurement_db.session import db_session_manager


def get_alert_query_service() -> AlertQueryService:
    return AlertQueryService(db_session_manager)
