import uuid
from datetime import datetime

from pydantic import BaseModel


class ScoreReasonItem(BaseModel):
    kind: str
    signal: str
    effect: str
    points: float
    detail: str


class TenderScoreResponse(BaseModel):
    tender_id: uuid.UUID
    scorer_name: str
    opportunity_score: float
    opportunity_bucket: str
    risk_score: float
    risk_bucket: str
    reasons: list[ScoreReasonItem]
    scored_at: datetime
