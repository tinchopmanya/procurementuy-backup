from app.services.document_text import DocumentTextQueryService
from procurement_db.session import db_session_manager


def get_document_text_query_service() -> DocumentTextQueryService:
    return DocumentTextQueryService(db_session_manager)
