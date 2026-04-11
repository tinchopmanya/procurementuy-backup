from __future__ import annotations

import uuid

from sqlalchemy import select

from app.schemas.score import ScoreReasonItem, TenderScoreResponse
from procurement_db.models import Tender, TenderScore


class TenderScoreQueryService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager

    def get_tender_score(self, tender_id_or_external_id: str) -> TenderScoreResponse:
        with self._session_manager.session() as session:
            tender = self._get_tender(session, tender_id_or_external_id)
            score = session.scalar(select(TenderScore).where(TenderScore.tender_id == tender.id))
            if score is None:
                raise LookupError("tender score not found")

        return TenderScoreResponse(
            tender_id=score.tender_id,
            scorer_name=score.scorer_name,
            opportunity_score=score.opportunity_score,
            opportunity_bucket=score.opportunity_bucket,
            risk_score=score.risk_score,
            risk_bucket=score.risk_bucket,
            reasons=[ScoreReasonItem(**reason) for reason in score.reasons_json],
            scored_at=score.scored_at,
        )

    def _get_tender(self, session, tender_id_or_external_id: str) -> Tender:
        tender = None
        try:
            tender_uuid = uuid.UUID(tender_id_or_external_id)
        except ValueError:
            tender_uuid = None
        if tender_uuid is not None:
            tender = session.scalar(select(Tender).where(Tender.id == tender_uuid))
        if tender is None:
            tender = session.scalar(select(Tender).where(Tender.external_id == tender_id_or_external_id))
        if tender is None:
            raise LookupError("tender not found")
        return tender
