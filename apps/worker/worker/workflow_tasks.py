from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
import uuid

from sqlalchemy import select

from procurement_db.models import Alert, Tender, TenderScore, WorkflowTask


VALID_WORKFLOW_TASK_STATUSES = {"open", "in_progress", "done", "dismissed"}


@dataclass(slots=True)
class WorkflowTaskCandidate:
    task_type: str
    title: str
    payload_json: dict
    alert_id: str | None = None


@dataclass(slots=True)
class RefreshWorkflowTasksResult:
    tenders_seen: int
    tasks_written: int


def derive_workflow_tasks(tender: Tender, score: TenderScore | None, alerts: list[Alert]) -> list[WorkflowTaskCandidate]:
    candidates: list[WorkflowTaskCandidate] = []
    alert_by_type = {alert.alert_type: alert for alert in alerts}

    if "closing_at_near" in alert_by_type:
        alert = alert_by_type["closing_at_near"]
        candidates.append(
            WorkflowTaskCandidate(
                task_type="review_closing_deadline",
                title="Revisar cierre proximo del tender",
                payload_json={"source_alert_type": alert.alert_type, "severity": alert.severity, **alert.payload_json},
                alert_id=str(alert.id),
            )
        )

    if "fecha_limite_consultas_cercana" in alert_by_type or "fecha_limite_consultas_vencida" in alert_by_type:
        alert = alert_by_type.get("fecha_limite_consultas_vencida") or alert_by_type.get("fecha_limite_consultas_cercana")
        candidates.append(
            WorkflowTaskCandidate(
                task_type="review_consultation_deadline",
                title="Revisar ventana de consultas",
                payload_json={"source_alert_type": alert.alert_type, "severity": alert.severity, **alert.payload_json},
                alert_id=str(alert.id),
            )
        )

    if "risk_score_high" in alert_by_type:
        alert = alert_by_type["risk_score_high"]
        candidates.append(
            WorkflowTaskCandidate(
                task_type="review_high_risk_tender",
                title="Revisar tender con riesgo alto",
                payload_json={"source_alert_type": alert.alert_type, "severity": alert.severity, **alert.payload_json},
                alert_id=str(alert.id),
            )
        )

    if "opportunity_score_high" in alert_by_type:
        alert = alert_by_type["opportunity_score_high"]
        candidates.append(
            WorkflowTaskCandidate(
                task_type="prioritize_high_opportunity_tender",
                title="Priorizar tender con oportunidad alta",
                payload_json={"source_alert_type": alert.alert_type, "severity": alert.severity, **alert.payload_json},
                alert_id=str(alert.id),
            )
        )

    if "critical_facts_incomplete" in alert_by_type or "documents_missing" in alert_by_type:
        alert = alert_by_type.get("documents_missing") or alert_by_type.get("critical_facts_incomplete")
        candidates.append(
            WorkflowTaskCandidate(
                task_type="complete_tender_information",
                title="Completar informacion faltante del tender",
                payload_json={"source_alert_type": alert.alert_type, "severity": alert.severity, **alert.payload_json},
                alert_id=str(alert.id),
            )
        )

    for alert_type in ("multa_diaria_pct_high", "garantia_mantenimiento_oferta_high", "garantia_cumplimiento_high"):
        if alert_type in alert_by_type:
            alert = alert_by_type[alert_type]
            candidates.append(
                WorkflowTaskCandidate(
                    task_type=f"review_{alert_type}",
                    title="Revisar condicion contractual exigente",
                    payload_json={"source_alert_type": alert.alert_type, "severity": alert.severity, **alert.payload_json},
                    alert_id=str(alert.id),
                )
            )

    return candidates


class RefreshWorkflowTasksService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager

    def run(self, limit: int | None = None, now: datetime | None = None) -> RefreshWorkflowTasksResult:
        now = now or datetime.now(UTC)
        with self._session_manager.session() as session:
            query = select(Tender).order_by(Tender.published_at.desc(), Tender.created_at.desc())
            if limit is not None:
                query = query.limit(limit)
            tenders = session.scalars(query).all()

            tasks_written = 0
            for tender in tenders:
                alerts = session.scalars(select(Alert).where(Alert.tender_id == tender.id)).all()
                score = session.scalar(select(TenderScore).where(TenderScore.tender_id == tender.id))
                candidates = derive_workflow_tasks(tender, score, alerts)

                existing_tasks = session.scalars(select(WorkflowTask).where(WorkflowTask.tender_id == tender.id)).all()
                existing_by_type = {task.task_type: task for task in existing_tasks}
                candidate_types = {candidate.task_type for candidate in candidates}

                for task in existing_tasks:
                    if task.task_type not in candidate_types and task.status in {"open", "in_progress"}:
                        task.status = "dismissed"
                        task.closed_at = now
                        task.updated_at = now

                for candidate in candidates:
                    task = existing_by_type.get(candidate.task_type)
                    if task is None:
                        task = WorkflowTask(
                            tender_id=tender.id,
                            alert_id=None,
                            task_type=candidate.task_type,
                            title=candidate.title,
                            status="open",
                            payload_json=candidate.payload_json,
                            updated_at=now,
                        )
                        session.add(task)
                    else:
                        if task.status == "dismissed":
                            task.status = "open"
                            task.closed_at = None
                        task.title = candidate.title
                        task.payload_json = candidate.payload_json
                        task.updated_at = now
                    task.alert_id = None if candidate.alert_id is None else next((alert.id for alert in alerts if str(alert.id) == candidate.alert_id), None)
                    tasks_written += 1

            session.commit()

        return RefreshWorkflowTasksResult(tenders_seen=len(tenders), tasks_written=tasks_written)


class WorkflowTaskCommandService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager

    def update_status(self, task_id: str, status: str) -> WorkflowTask:
        if status not in VALID_WORKFLOW_TASK_STATUSES:
            raise ValueError("invalid workflow task status")
        try:
            task_uuid = uuid.UUID(task_id)
        except ValueError as exc:
            raise LookupError("workflow task not found") from exc

        with self._session_manager.session() as session:
            task = session.get(WorkflowTask, task_uuid)
            if task is None:
                raise LookupError("workflow task not found")
            task.status = status
            task.updated_at = datetime.now(UTC)
            task.closed_at = task.updated_at if status in {"done", "dismissed"} else None
            session.commit()
            session.refresh(task)
            return task
