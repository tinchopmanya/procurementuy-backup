from fastapi.testclient import TestClient

from app.dependencies import health as health_dependencies
from app.main import create_app


class StubDatabaseHealthService:
    def __init__(self, latency_ms: int = 1, should_fail: bool = False) -> None:
        self.latency_ms = latency_ms
        self.should_fail = should_fail

    def check(self) -> int:
        if self.should_fail:
            raise RuntimeError("database unavailable")
        return self.latency_ms


class StubNeo4jHealthService:
    def __init__(self, latency_ms: int = 2, should_fail: bool = False) -> None:
        self.latency_ms = latency_ms
        self.should_fail = should_fail

    def check(self) -> int:
        if self.should_fail:
            raise RuntimeError("neo4j unavailable")
        return self.latency_ms


def build_client() -> TestClient:
    app = create_app()
    return TestClient(app)


def test_health_ok() -> None:
    client = build_client()
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "api"}


def test_health_db_ok() -> None:
    client = build_client()
    client.app.dependency_overrides[health_dependencies.get_db_health_service] = lambda: StubDatabaseHealthService(latency_ms=7)

    response = client.get("/api/v1/health/db")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "postgres", "latency_ms": 7}


def test_health_db_unavailable() -> None:
    client = build_client()
    client.app.dependency_overrides[health_dependencies.get_db_health_service] = lambda: StubDatabaseHealthService(should_fail=True)

    response = client.get("/api/v1/health/db")

    assert response.status_code == 503
    assert response.json()["detail"]["service"] == "postgres"


def test_health_neo4j_ok() -> None:
    client = build_client()
    client.app.dependency_overrides[health_dependencies.get_neo4j_health_service] = lambda: StubNeo4jHealthService(latency_ms=9)

    response = client.get("/api/v1/health/neo4j")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "neo4j", "latency_ms": 9}


def test_health_neo4j_unavailable() -> None:
    client = build_client()
    client.app.dependency_overrides[health_dependencies.get_neo4j_health_service] = lambda: StubNeo4jHealthService(should_fail=True)

    response = client.get("/api/v1/health/neo4j")

    assert response.status_code == 503
    assert response.json()["detail"]["service"] == "neo4j"
