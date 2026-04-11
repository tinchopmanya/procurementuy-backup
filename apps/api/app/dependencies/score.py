from app.services.score import TenderScoreQueryService
from procurement_db.session import db_session_manager


def get_tender_score_query_service() -> TenderScoreQueryService:
    return TenderScoreQueryService(db_session_manager)
