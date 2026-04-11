from __future__ import annotations

from contextlib import contextmanager
from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.dependencies import task as task_dependencies
from app.main import create_app
from app.services.task import WorkflowTaskMutationService, WorkflowTaskQueryService
from procurement_db.base import Base
from procurement_db.models import Alert, Tender, TenderScore, WorkflowTask
from worker.workflow_tasks import RefreshWorkflowTasksService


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


def seed_workflow_fixture(session_manager: StubSessionManager) -> Tender:
    now = datetime(2026, 4, 8, 16, 0, tzinfo=UTC)
    with session_manager.session() as session:
        tender = Tender(
            external_id="arce-current-calls:task-1",
            title="Tender con workflow",
            status="active",
            published_at=now,
        )
        score = TenderScore(
            tender=tender,
            scorer_name="deterministic_tender_score_v1",
            opportunity_score=80.0,
            opportunity_bucket="high",
            risk_score=85.0,
            risk_bucket="high",
            reasons_json=[],
            scored_at=now,
        )
        session.add_all(
            [
                tender,
                score,
                Alert(
                    tender=tender,
                    alert_type="closing_at_near",
                    severity="high",
                    message="El cierre ocurre pronto",
                    payload_json={"hours_to_close": 12},
                    triggered_at=now,
                    updated_at=now,
                ),
                Alert(
                    tender=tender,
                    alert_type="risk_score_high",
                    severity="high",
                    message="Risk score alto",
                    payload_json={"risk_score": 85.0},
                    triggered_at=now,
                    updated_at=now,
                ),
                Alert(
                    tender=tender,
                    alert_type="critical_facts_incomplete",
                    severity="medium",
                    message="Faltan facts criticos",
                    payload_json={"missing_facts": ["closing_at"]},
                    triggered_at=now,
                    updated_at=now,
                ),
            ]
        )
        session.commit()
        session.refresh(tender)
        return tender


def test_refresh_workflow_tasks_derives_tasks_from_alerts() -> None:
    session_manager = build_session_manager()
    tender = seed_workflow_fixture(session_manager)

    result = RefreshWorkflowTasksService(session_manager).run(limit=10, now=datetime(2026, 4, 8, 16, 0, tzinfo=UTC))

    assert result.tenders_seen == 1
    assert result.tasks_written >= 3

    with session_manager.session() as session:
        tasks = session.scalars(select(WorkflowTask).where(WorkflowTask.tender_id == tender.id).order_by(WorkflowTask.task_type.asc())).all()

    task_types = {task.task_type for task in tasks}
    assert "review_closing_deadline" in task_types
    assert "review_high_risk_tender" in task_types
    assert "complete_tender_information" in task_types
    assert all(task.status == "open" for task in tasks)


def test_refresh_workflow_tasks_is_idempotent_by_task_type() -> None:
    session_manager = build_session_manager()
    tender = seed_workflow_fixture(session_manager)
    service = RefreshWorkflowTasksService(session_manager)
    now = datetime(2026, 4, 8, 16, 0, tzinfo=UTC)

    first = service.run(limit=10, now=now)
    second = service.run(limit=10, now=now)

    assert first.tasks_written == second.tasks_written
    with session_manager.session() as session:
        tasks = session.scalars(select(WorkflowTask).where(WorkflowTask.tender_id == tender.id)).all()
    assert len(tasks) == first.tasks_written


def test_tasks_endpoints_list_and_update_status() -> None:
    session_manager = build_session_manager()
    seed_workflow_fixture(session_manager)
    RefreshWorkflowTasksService(session_manager).run(limit=10, now=datetime(2026, 4, 8, 16, 0, tzinfo=UTC))

    app = create_app()
    app.dependency_overrides[task_dependencies.get_workflow_task_query_service] = lambda: WorkflowTaskQueryService(session_manager)
    app.dependency_overrides[task_dependencies.get_workflow_task_mutation_service] = lambda: WorkflowTaskMutationService(session_manager)
    client = TestClient(app)

    list_response = client.get("/api/v1/tasks?limit=10")
    assert list_response.status_code == 200
    payload = list_response.json()
    assert len(payload["items"]) >= 1
    task_id = payload["items"][0]["id"]
    assert payload["items"][0]["tender_title"] == "Tender con workflow"
    assert payload["items"][0]["summary"]

    patch_response = client.patch(f"/api/v1/tasks/{task_id}", json={"status": "done"})
    assert patch_response.status_code == 200
    updated = patch_response.json()
    assert updated["status"] == "done"
    assert updated["closed_at"] is not None

    ordered_response = client.get("/api/v1/tasks?limit=10&order=updated_desc")
    assert ordered_response.status_code == 200


def test_tasks_update_rejects_invalid_status() -> None:
    session_manager = build_session_manager()
    seed_workflow_fixture(session_manager)
    RefreshWorkflowTasksService(session_manager).run(limit=10, now=datetime(2026, 4, 8, 16, 0, tzinfo=UTC))

    app = create_app()
    app.dependency_overrides[task_dependencies.get_workflow_task_query_service] = lambda: WorkflowTaskQueryService(session_manager)
    app.dependency_overrides[task_dependencies.get_workflow_task_mutation_service] = lambda: WorkflowTaskMutationService(session_manager)
    client = TestClient(app)

    task_id = client.get("/api/v1/tasks?limit=1").json()["items"][0]["id"]
    response = client.patch(f"/api/v1/tasks/{task_id}", json={"status": "invalid"})

    assert response.status_code == 400
