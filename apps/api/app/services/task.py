from __future__ import annotations

import uuid

from sqlalchemy import func, select

from app.schemas.task import WorkflowTaskItem
from procurement_db.models import Alert, Document, ExtractedFact, Tender, TenderScore, WorkflowTask
from worker.workflow_tasks import WorkflowTaskCommandService


class WorkflowTaskQueryService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager

    def list_tasks(self, limit: int = 100, offset: int = 0, order: str = "updated_desc") -> list[WorkflowTaskItem]:
        with self._session_manager.session() as session:
            order_clause = {
                "created_desc": (WorkflowTask.created_at.desc(), WorkflowTask.updated_at.desc()),
                "created_asc": (WorkflowTask.created_at.asc(), WorkflowTask.updated_at.asc()),
                "updated_asc": (WorkflowTask.updated_at.asc(), WorkflowTask.created_at.asc()),
            }.get(order, (WorkflowTask.updated_at.desc(), WorkflowTask.created_at.desc()))
            tasks = session.scalars(select(WorkflowTask).order_by(*order_clause).offset(offset).limit(limit)).all()
            tender_ids = [task.tender_id for task in tasks]
            alert_ids = [task.alert_id for task in tasks if task.alert_id is not None]
            tender_map = {
                tender.id: tender for tender in session.scalars(select(Tender).where(Tender.id.in_(tender_ids))).all()
            } if tender_ids else {}
            score_map = {
                score.tender_id: score for score in session.scalars(select(TenderScore).where(TenderScore.tender_id.in_(tender_ids))).all()
            } if tender_ids else {}
            alert_map = {
                alert.id: alert for alert in session.scalars(select(Alert).where(Alert.id.in_(alert_ids))).all()
            } if alert_ids else {}
            document_stats = {
                tender_id: (count, latest_document_at)
                for tender_id, count, latest_document_at in session.execute(
                    select(Document.tender_id, func.count(Document.id), func.max(Document.downloaded_at))
                    .where(Document.tender_id.in_(tender_ids))
                    .group_by(Document.tender_id)
                ).all()
            } if tender_ids else {}
            organization_map = self._organization_by_tender(session, tender_ids)

        return [self._to_item(task, tender_map, score_map, alert_map, document_stats, organization_map) for task in tasks]

    def _to_item(
        self,
        task: WorkflowTask,
        tender_map: dict[uuid.UUID, Tender] | None = None,
        score_map: dict[uuid.UUID, TenderScore] | None = None,
        alert_map: dict[uuid.UUID, Alert] | None = None,
        document_stats: dict[uuid.UUID, tuple[int, object]] | None = None,
        organization_map: dict[uuid.UUID, str] | None = None,
    ) -> WorkflowTaskItem:
        tender_map = tender_map or {}
        score_map = score_map or {}
        alert_map = alert_map or {}
        document_stats = document_stats or {}
        organization_map = organization_map or {}
        tender = tender_map.get(task.tender_id)
        score = score_map.get(task.tender_id)
        related_alert = alert_map.get(task.alert_id) if task.alert_id is not None else None
        document_count, latest_document_at = document_stats.get(task.tender_id, (0, None))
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
            tender_external_id=tender.external_id if tender else None,
            tender_title=tender.title if tender else None,
            organization_name=organization_map.get(task.tender_id),
            document_count=document_count,
            latest_document_at=latest_document_at,
            opportunity_score=score.opportunity_score if score else None,
            opportunity_bucket=score.opportunity_bucket if score else None,
            risk_score=score.risk_score if score else None,
            risk_bucket=score.risk_bucket if score else None,
            related_alert_type=related_alert.alert_type if related_alert else None,
            summary=self._summary_for_task(task, tender, organization_map.get(task.tender_id), document_count, related_alert),
        )

    def _organization_by_tender(self, session, tender_ids: list[uuid.UUID]) -> dict[uuid.UUID, str]:
        if not tender_ids:
            return {}
        rows = session.execute(
            select(Document.tender_id, ExtractedFact.fact_value_text, ExtractedFact.fact_value)
            .join(ExtractedFact, ExtractedFact.document_id == Document.id)
            .where(Document.tender_id.in_(tender_ids), ExtractedFact.fact_name == "organismo")
            .order_by(Document.tender_id.asc(), ExtractedFact.created_at.asc())
        ).all()
        items: dict[uuid.UUID, str] = {}
        for tender_id, fact_value_text, fact_value in rows:
            if tender_id not in items:
                items[tender_id] = fact_value_text or fact_value
        return items

    def _summary_for_task(
        self,
        task: WorkflowTask,
        tender: Tender | None,
        organization_name: str | None,
        document_count: int,
        related_alert: Alert | None,
    ) -> str:
        tender_part = tender.title if tender else "Tender sin titulo"
        alert_part = related_alert.alert_type if related_alert else task.task_type
        org_part = organization_name or "organismo sin identificar"
        return f"{task.title} | {alert_part} | {tender_part} | {org_part} | documentos {document_count}"


class WorkflowTaskMutationService:
    def __init__(self, session_manager) -> None:
        self._command = WorkflowTaskCommandService(session_manager)
        self._query = WorkflowTaskQueryService(session_manager)

    def update_status(self, task_id: str, status: str) -> WorkflowTaskItem:
        task = self._command.update_status(task_id, status)
        return self._query._to_item(task)
