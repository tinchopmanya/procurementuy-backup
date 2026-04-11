import uuid
from datetime import datetime

from pydantic import BaseModel


class AlertItem(BaseModel):
    id: uuid.UUID
    tender_id: uuid.UUID
    alert_type: str
    severity: str
    message: str
    payload_json: dict
    triggered_at: datetime
    updated_at: datetime
    tender_external_id: str | None = None
    tender_title: str | None = None
    organization_name: str | None = None
    document_count: int = 0
    latest_document_at: datetime | None = None
    opportunity_score: float | None = None
    opportunity_bucket: str | None = None
    risk_score: float | None = None
    risk_bucket: str | None = None
    summary: str | None = None


class AlertsResponse(BaseModel):
    items: list[AlertItem]
