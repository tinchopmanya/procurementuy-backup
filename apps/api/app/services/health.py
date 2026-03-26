from __future__ import annotations

import time

from procurement_db.session import DatabaseSessionManager
from procurement_utils.neo4j import Neo4jClient


class DatabaseHealthService:
    def __init__(self, session_manager: DatabaseSessionManager) -> None:
        self._session_manager = session_manager

    def check(self) -> int:
        start = time.perf_counter()
        self._session_manager.execute_healthcheck()
        return int((time.perf_counter() - start) * 1000)


class Neo4jHealthService:
    def __init__(self, client: Neo4jClient) -> None:
        self._client = client

    def check(self) -> int:
        start = time.perf_counter()
        self._client.verify_connectivity()
        return int((time.perf_counter() - start) * 1000)

