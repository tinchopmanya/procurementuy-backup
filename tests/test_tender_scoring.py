from __future__ import annotations

from contextlib import contextmanager
from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.dependencies import score as score_dependencies
from app.main import create_app
from app.services.score import TenderScoreQueryService
from procurement_db.base import Base
from procurement_db.models import Document, ExtractedFact, ExtractionRun, Tender, TenderScore
from worker.tender_scoring import ScoreTendersService, compute_tender_score, select_best_facts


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


def seed_scoring_fixture(session_manager: StubSessionManager) -> Tender:
    with session_manager.session() as session:
        extraction_run = ExtractionRun(
            extractor_name="deterministic_rules_v1",
            status="completed",
            started_at=datetime(2026, 4, 8, 8, 5, tzinfo=UTC),
            finished_at=datetime(2026, 4, 8, 8, 6, tzinfo=UTC),
            documents_seen=1,
            facts_written=10,
        )
        tender = Tender(
            external_id="arce-current-calls:score-1",
            title="Tender scoreable",
            status="active",
            procurement_method="licitacion publica",
            published_at=datetime(2026, 4, 8, 8, 0, tzinfo=UTC),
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
            downloaded_at=datetime(2026, 4, 8, 8, 10, tzinfo=UTC),
        )
        session.add_all(
            [
                extraction_run,
                tender,
                document,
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
                    fact_name="closing_at",
                    fact_value="2026-04-15T17:00:00+00:00",
                    fact_value_text="15/04/2026 17:00",
                    source_snippet="Fecha limite: 15/04/2026 17:00",
                    page_from=1,
                    page_to=1,
                    confidence=0.99,
                    extractor_name="deterministic_rules_v1",
                ),
                ExtractedFact(
                    extraction_run=extraction_run,
                    document=document,
                    fact_name="procurement_method",
                    fact_value="licitacion publica",
                    fact_value_text="licitacion publica",
                    source_snippet="Procedimiento: Licitacion Publica",
                    page_from=1,
                    page_to=1,
                    confidence=0.97,
                    extractor_name="deterministic_rules_v1",
                ),
                ExtractedFact(
                    extraction_run=extraction_run,
                    document=document,
                    fact_name="criterio_precio",
                    fact_value="menor precio",
                    fact_value_text="menor precio",
                    source_snippet="Criterio: menor precio",
                    page_from=1,
                    page_to=1,
                    confidence=0.97,
                    extractor_name="deterministic_rules_v1",
                ),
                ExtractedFact(
                    extraction_run=extraction_run,
                    document=document,
                    fact_name="garantia_mantenimiento_oferta",
                    fact_value="1%",
                    fact_value_text="1%",
                    fact_value_num=1.0,
                    unit="pct",
                    source_snippet="Garantia de mantenimiento de oferta: 1%",
                    page_from=2,
                    page_to=2,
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
                    page_from=2,
                    page_to=2,
                    confidence=0.98,
                    extractor_name="deterministic_rules_v1",
                ),
                ExtractedFact(
                    extraction_run=extraction_run,
                    document=document,
                    fact_name="multa_diaria_pct",
                    fact_value="0.5%",
                    fact_value_text="0.5%",
                    fact_value_num=0.5,
                    unit="pct",
                    source_snippet="Multa diaria: 0.5%",
                    page_from=2,
                    page_to=2,
                    confidence=0.97,
                    extractor_name="deterministic_rules_v1",
                ),
                ExtractedFact(
                    extraction_run=extraction_run,
                    document=document,
                    fact_name="plazo_entrega",
                    fact_value="30 dias corridos",
                    fact_value_text="30 dias corridos",
                    fact_value_num=30.0,
                    unit="dias_corridos",
                    source_snippet="Plazo de entrega: 30 dias corridos",
                    page_from=2,
                    page_to=2,
                    confidence=0.96,
                    extractor_name="deterministic_rules_v1",
                ),
                ExtractedFact(
                    extraction_run=extraction_run,
                    document=document,
                    fact_name="fecha_limite_consultas",
                    fact_value="2026-04-10T15:00:00+00:00",
                    fact_value_text="10/04/2026 15:00",
                    source_snippet="Fecha limite de consultas: 10/04/2026 15:00",
                    page_from=2,
                    page_to=2,
                    confidence=0.98,
                    extractor_name="deterministic_rules_v1",
                ),
            ]
        )
        session.commit()
        session.refresh(tender)
        return tender


def test_compute_tender_score_is_explainable() -> None:
    session_manager = build_session_manager()
    tender = seed_scoring_fixture(session_manager)

    with session_manager.session() as session:
        documents = session.scalars(select(Document).where(Document.tender_id == tender.id)).all()
        facts = session.scalars(select(ExtractedFact).join(Document).where(Document.tender_id == tender.id)).all()

    result = compute_tender_score(tender, documents, select_best_facts(facts))

    assert result.opportunity_score > 70
    assert result.opportunity_bucket == "high"
    assert result.risk_score > 20
    assert any(reason.signal == "documents" for reason in result.reasons)
    assert any(reason.signal == "garantia_cumplimiento" for reason in result.reasons)


def test_score_tenders_service_persists_score_and_reasons() -> None:
    session_manager = build_session_manager()
    tender = seed_scoring_fixture(session_manager)

    result = ScoreTendersService(session_manager).run(limit=10)

    assert result.tenders_seen == 1
    assert result.scores_written == 1

    with session_manager.session() as session:
        score = session.scalar(select(TenderScore).where(TenderScore.tender_id == tender.id))

    assert score is not None
    assert score.opportunity_bucket == "high"
    assert score.risk_bucket in {"low", "medium", "high"}
    assert score.reasons_json
    assert any(reason["signal"] == "critical_fact_coverage" for reason in score.reasons_json)


def test_get_tender_score_endpoint_returns_persisted_score() -> None:
    session_manager = build_session_manager()
    tender = seed_scoring_fixture(session_manager)
    ScoreTendersService(session_manager).run(limit=10)

    app = create_app()
    app.dependency_overrides[score_dependencies.get_tender_score_query_service] = lambda: TenderScoreQueryService(
        session_manager
    )
    client = TestClient(app)

    response = client.get(f"/api/v1/tenders/{tender.external_id}/score")

    assert response.status_code == 200
    payload = response.json()
    assert payload["tender_id"] == str(tender.id)
    assert payload["opportunity_bucket"] == "high"
    assert len(payload["reasons"]) >= 3


def test_get_tender_score_endpoint_returns_404_when_missing() -> None:
    session_manager = build_session_manager()
    app = create_app()
    app.dependency_overrides[score_dependencies.get_tender_score_query_service] = lambda: TenderScoreQueryService(
        session_manager
    )
    client = TestClient(app)

    response = client.get("/api/v1/tenders/arce-current-calls:missing-score/score")

    assert response.status_code == 404
