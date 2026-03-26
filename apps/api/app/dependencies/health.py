from app.services.health import DatabaseHealthService, Neo4jHealthService
from procurement_db.session import db_session_manager
from procurement_utils.neo4j import neo4j_client


def get_db_health_service() -> DatabaseHealthService:
    return DatabaseHealthService(db_session_manager)


def get_neo4j_health_service() -> Neo4jHealthService:
    return Neo4jHealthService(neo4j_client)

