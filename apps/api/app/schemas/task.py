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


class WorkflowTasksResponse(BaseModel):
    items: list[WorkflowTaskItem]


class WorkflowTaskStatusUpdateRequest(BaseModel):
    status: str
