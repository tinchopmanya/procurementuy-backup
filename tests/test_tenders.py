from __future__ import annotations

from contextlib import contextmanager
from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.dependencies import tender as tender_dependencies
from app.main import create_app
from app.services.tender import TenderQueryService
from procurement_db.base import Base
from procurement_db.models import Tender


class StubSessionManager:
    def __init__(self, session_factory) -> None:
        self._session_factory = session_factory

    @contextmanager
    def session(self):
        session = self._session_factory()
        try:
            yield session
        finally:
            session.close()


def build_client() -> TestClient:
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    with session_factory() as session:
        session.add_all(
            [
                Tender(
                    external_id="arce-current-calls:2",
                    title="Compra 2",
                    summary="Segunda compra",
                    status="active",
                    procurement_method="CD",
                    source_record_id="2",
                    published_at=datetime(2026, 4, 7, 10, 0, tzinfo=UTC),
                ),
                Tender(
                    external_id="arce-current-calls:1",
                    title="Compra 1",
                    summary="Primera compra",
                    status="active",
                    procurement_method="LA",
                    source_record_id="1",
                    published_at=datetime(2026, 4, 6, 10, 0, tzinfo=UTC),
                ),
            ]
        )
        session.commit()

    app = create_app()
    app.dependency_overrides[tender_dependencies.get_tender_query_service] = lambda: TenderQueryService(
        StubSessionManager(session_factory)
    )
    return TestClient(app)


def test_list_tenders_returns_latest_items() -> None:
    client = build_client()

    response = client.get("/api/v1/tenders?limit=1")

    assert response.status_code == 200
    payload = response.json()
    assert len(payload["items"]) == 1
    assert payload["items"][0]["id"] is not None
    assert payload["items"][0]["external_id"] == "arce-current-calls:2"
    assert payload["items"][0]["procurement_method"] == "CD"
    assert payload["items"][0]["created_at"] is not None
    assert payload["items"][0]["document_count"] == 0


def test_list_tenders_supports_order_and_offset() -> None:
    client = build_client()

    response = client.get("/api/v1/tenders?limit=1&offset=1&order=published_desc")

    assert response.status_code == 200
    payload = response.json()
    assert len(payload["items"]) == 1
    assert payload["items"][0]["external_id"] == "arce-current-calls:1"
