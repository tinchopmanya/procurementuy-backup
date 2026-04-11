from app.services.document import DocumentQueryService
from procurement_db.session import db_session_manager


def get_document_query_service() -> DocumentQueryService:
    return DocumentQueryService(db_session_manager)
