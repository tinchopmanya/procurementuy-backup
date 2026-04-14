from app.services.graph import GraphQueryService
from procurement_db.session import db_session_manager


def get_graph_query_service() -> GraphQueryService:
    return GraphQueryService(db_session_manager)
