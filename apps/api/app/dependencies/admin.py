from app.services.admin import OperationsSummaryService
from procurement_db.session import db_session_manager


def get_operations_summary_service() -> OperationsSummaryService:
    return OperationsSummaryService(db_session_manager)
