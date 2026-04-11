import uuid
from datetime import datetime

from pydantic import BaseModel


class WorkflowTaskItem(BaseModel):
    id: uuid.UUID
    tender_id: uuid.UUID
    alert_id: uuid.UUID | None
    task_type: str
    title: str
    status: str
    payload_json: dict
    created_at: datetime
    updated_at: datetime
    closed_at: datetime | None
    tender_external_id: str | None = None
    tender_title: str | None = None
    organization_name: str | None = None
    document_count: int = 0
    latest_document_at: datetime | None = None
    opportunity_score: float | None = None
    opportunity_bucket: str | None = None
    risk_score: float | None = None
    risk_bucket: str | None = None
    related_alert_type: str | None = None
    summary: str | None = None


class WorkflowTasksResponse(BaseModel):
    items: list[WorkflowTaskItem]


class WorkflowTaskStatusUpdateRequest(BaseModel):
    status: str
