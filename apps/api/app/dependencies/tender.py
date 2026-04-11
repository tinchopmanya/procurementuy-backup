from app.services.tender import TenderQueryService
from procurement_db.session import db_session_manager


def get_tender_query_service() -> TenderQueryService:
    return TenderQueryService(db_session_manager)
