from __future__ import annotations

from sqlalchemy import desc, select

from app.schemas.task import WorkflowTaskItem
from procurement_db.models import WorkflowTask
from worker.workflow_tasks import WorkflowTaskCommandService


class WorkflowTaskQueryService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager

    def list_tasks(self, limit: int = 100) -> list[WorkflowTaskItem]:
        with self._session_manager.session() as session:
            tasks = session.scalars(
                select(WorkflowTask).order_by(desc(WorkflowTask.updated_at), desc(WorkflowTask.created_at)).limit(limit)
            ).all()
        return [self._to_item(task) for task in tasks]

    def _to_item(self, task: WorkflowTask) -> WorkflowTaskItem:
        return WorkflowTaskItem(
            id=task.id,
            tender_id=task.tender_id,
            alert_id=task.alert_id,
            task_type=task.task_type,
            title=task.title,
            status=task.status,
            payload_json=task.payload_json,
            created_at=task.created_at,
            updated_at=task.updated_at,
            closed_at=task.closed_at,
        )


class WorkflowTaskMutationService:
    def __init__(self, session_manager) -> None:
        self._command = WorkflowTaskCommandService(session_manager)
        self._query = WorkflowTaskQueryService(session_manager)

    def update_status(self, task_id: str, status: str) -> WorkflowTaskItem:
        task = self._command.update_status(task_id, status)
        return self._query._to_item(task)
