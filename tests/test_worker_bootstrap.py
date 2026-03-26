import logging

from worker.main import verify_neo4j_with_retry


def test_verify_neo4j_with_retry_succeeds_after_retry(monkeypatch) -> None:
    attempts = {"count": 0}

    def flaky_verify() -> None:
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise RuntimeError("neo4j unavailable")

    monkeypatch.setattr("worker.main.neo4j_client.verify_connectivity", flaky_verify)
    monkeypatch.setattr("worker.main.time.sleep", lambda _: None)

    result = verify_neo4j_with_retry(logging.getLogger("test-worker"), attempts=5, delay_seconds=0)

    assert result is True
    assert attempts["count"] == 3


def test_verify_neo4j_with_retry_returns_false_after_last_attempt(monkeypatch) -> None:
    attempts = {"count": 0}

    def always_fail() -> None:
        attempts["count"] += 1
        raise RuntimeError("neo4j unavailable")

    monkeypatch.setattr("worker.main.neo4j_client.verify_connectivity", always_fail)
    monkeypatch.setattr("worker.main.time.sleep", lambda _: None)

    result = verify_neo4j_with_retry(logging.getLogger("test-worker"), attempts=4, delay_seconds=0)

    assert result is False
    assert attempts["count"] == 4
