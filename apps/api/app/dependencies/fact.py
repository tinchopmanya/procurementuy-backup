from app.services.fact import FactQueryService
from procurement_db.session import db_session_manager


def get_fact_query_service() -> FactQueryService:
    return FactQueryService(db_session_manager)
