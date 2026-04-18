from __future__ import annotations

from neo4j import GraphDatabase

from procurement_utils.settings import get_settings


class Neo4jClient:
    def __init__(self) -> None:
        self._driver = None

    def _ensure_driver(self):
        if self._driver is None:
            settings = get_settings()
            self._driver = GraphDatabase.driver(
                settings.neo4j_uri,
                auth=(settings.neo4j_user, settings.neo4j_password),
            )
        return self._driver

    def verify_connectivity(self) -> None:
        settings = get_settings()
        driver = self._ensure_driver()
        driver.verify_connectivity()
        with driver.session(database=settings.neo4j_database) as session:
            session.run("RETURN 1 AS ok").single()

    def run_query(self, query: str, parameters: dict | None = None) -> list[dict]:
        settings = get_settings()
        driver = self._ensure_driver()
        with driver.session(database=settings.neo4j_database) as session:
            result = session.run(query, parameters or {})
            if result is None:
                return []
            return [record.data() for record in result]

    def close(self) -> None:
        if self._driver is not None:
            self._driver.close()
            self._driver = None


neo4j_client = Neo4jClient()
