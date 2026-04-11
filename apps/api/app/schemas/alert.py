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


class AlertsResponse(BaseModel):
    items: list[AlertItem]
