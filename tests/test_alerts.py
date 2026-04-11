from __future__ import annotations

from contextlib import contextmanager
from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.dependencies import alert as alert_dependencies
from app.main import create_app
from app.services.alert import AlertQueryService
from procurement_db.base import Base
from procurement_db.models import Alert, Document, ExtractedFact, ExtractionRun, Tender, TenderScore
from worker.alerts import RefreshAlertsService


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


def build_session_manager() -> StubSessionManager:
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    return StubSessionManager(session_factory)


def seed_alert_fixture(session_manager: StubSessionManager) -> Tender:
    now = datetime(2026, 4, 8, 12, 0, tzinfo=UTC)
    with session_manager.session() as session:
        extraction_run = ExtractionRun(
            extractor_name="deterministic_rules_v1",
            status="completed",
            started_at=now,
            finished_at=now,
            documents_seen=1,
            facts_written=5,
        )
        tender = Tender(
            external_id="arce-current-calls:alert-1",
            title="Tender alertable",
            status="active",
            procurement_method="compra directa",
            published_at=now,
            closing_at=datetime(2026, 4, 9, 8, 0, tzinfo=UTC),
        )
        document = Document(
            tender=tender,
            document_type="pliego",
            file_name="pliego.pdf",
            title="Pliego",
            source_url="https://example.test/pliego.pdf",
            storage_path="docs/pliego.pdf",
            sha256="a" * 64,
            mime_type="application/pdf",
            downloaded_at=now,
        )
        score = TenderScore(
            tender=tender,
            scorer_name="deterministic_tender_score_v1",
            opportunity_score=75.0,
            opportunity_bucket="high",
            risk_score=82.0,
            risk_bucket="high",
            reasons_json=[{"signal": "documents", "detail": "1 documento"}],
            scored_at=now,
        )
        session.add_all(
            [
                extraction_run,
                tender,
                document,
                score,
                ExtractedFact(
                    extraction_run=extraction_run,
                    document=document,
                    fact_name="organismo",
                    fact_value="Intendencia de Montevideo",
                    fact_value_text="Intendencia de Montevideo",
                    source_snippet="Organismo: Intendencia de Montevideo",
                    page_from=1,
                    page_to=1,
                    confidence=0.98,
                    extractor_name="deterministic_rules_v1",
                ),
                ExtractedFact(
                    extraction_run=extraction_run,
                    document=document,
                    fact_name="nro_licitacion",
                    fact_value="123/2026",
                    fact_value_text="123/2026",
                    source_snippet="Numero 123/2026",
                    page_from=1,
                    page_to=1,
                    confidence=0.98,
                    extractor_name="deterministic_rules_v1",
                ),
                ExtractedFact(
                    extraction_run=extraction_run,
                    document=document,
                    fact_name="fecha_limite_consultas",
                    fact_value="2026-04-08T18:00:00+00:00",
                    fact_value_text="08/04/2026 18:00",
                    source_snippet="Fecha limite de consultas: 08/04/2026 18:00",
                    page_from=1,
                    page_to=1,
                    confidence=0.98,
                    extractor_name="deterministic_rules_v1",
                ),
                ExtractedFact(
                    extraction_run=extraction_run,
                    document=document,
                    fact_name="garantia_cumplimiento",
                    fact_value="5%",
                    fact_value_text="5%",
                    fact_value_num=5.0,
                    unit="pct",
                    source_snippet="Garantia de cumplimiento: 5%",
                    page_from=1,
                    page_to=1,
                    confidence=0.98,
                    extractor_name="deterministic_rules_v1",
                ),
                ExtractedFact(
                    extraction_run=extraction_run,
                    document=document,
                    fact_name="multa_diaria_pct",
                    fact_value="1.2%",
                    fact_value_text="1.2%",
                    fact_value_num=1.2,
                    unit="pct",
                    source_snippet="Multa diaria: 1.2%",
                    page_from=1,
                    page_to=1,
                    confidence=0.97,
                    extractor_name="deterministic_rules_v1",
                ),
            ]
        )
        session.commit()
        session.refresh(tender)
        return tender


def test_refresh_alerts_persists_deterministic_alerts() -> None:
    session_manager = build_session_manager()
    tender = seed_alert_fixture(session_manager)
    now = datetime(2026, 4, 8, 12, 0, tzinfo=UTC)

    result = RefreshAlertsService(session_manager).run(limit=10, now=now)

    assert result.tenders_seen == 1
    assert result.alerts_written >= 5

    with session_manager.session() as session:
        alerts = session.scalars(select(Alert).where(Alert.tender_id == tender.id).order_by(Alert.alert_type.asc())).all()

    alert_types = {alert.alert_type for alert in alerts}
    assert "closing_at_near" in alert_types
    assert "fecha_limite_consultas_cercana" in alert_types
    assert "risk_score_high" in alert_types
    assert "opportunity_score_high" in alert_types
    assert "critical_facts_incomplete" in alert_types
    assert "multa_diaria_pct_high" in alert_types
    assert any(alert.payload_json for alert in alerts)


def test_refresh_alerts_replaces_previous_alerts_for_same_tender() -> None:
    session_manager = build_session_manager()
    tender = seed_alert_fixture(session_manager)
    now = datetime(2026, 4, 8, 12, 0, tzinfo=UTC)
    service = RefreshAlertsService(session_manager)

    first = service.run(limit=10, now=now)
    second = service.run(limit=10, now=now)

    assert first.alerts_written == second.alerts_written
    with session_manager.session() as session:
        alerts = session.scalars(select(Alert).where(Alert.tender_id == tender.id)).all()
    assert len(alerts) == first.alerts_written


def test_get_alerts_endpoint_returns_alerts() -> None:
    session_manager = build_session_manager()
    seed_alert_fixture(session_manager)
    RefreshAlertsService(session_manager).run(limit=10, now=datetime(2026, 4, 8, 12, 0, tzinfo=UTC))

    app = create_app()
    app.dependency_overrides[alert_dependencies.get_alert_query_service] = lambda: AlertQueryService(session_manager)
    client = TestClient(app)

    response = client.get("/api/v1/alerts?limit=5")

    assert response.status_code == 200
    payload = response.json()
    assert len(payload["items"]) >= 1
    assert payload["items"][0]["alert_type"]
    assert payload["items"][0]["payload_json"] is not None
    assert payload["items"][0]["tender_title"] == "Tender alertable"
    assert payload["items"][0]["organization_name"] == "Intendencia de Montevideo"
    assert payload["items"][0]["document_count"] == 1
    assert payload["items"][0]["summary"]

    ordered_response = client.get("/api/v1/alerts?limit=5&order=updated_desc")
    assert ordered_response.status_code == 200
