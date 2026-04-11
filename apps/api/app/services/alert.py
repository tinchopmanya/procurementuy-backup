from __future__ import annotations

import uuid

from sqlalchemy import desc, func, select

from app.schemas.alert import AlertItem
from procurement_db.models import Alert, Document, ExtractedFact, Tender, TenderScore


class AlertQueryService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager

    def list_alerts(self, limit: int = 100, offset: int = 0, order: str = "triggered_desc") -> list[AlertItem]:
        with self._session_manager.session() as session:
            order_clause = {
                "updated_desc": (Alert.updated_at.desc(), Alert.created_at.desc()),
                "updated_asc": (Alert.updated_at.asc(), Alert.created_at.asc()),
                "triggered_asc": (Alert.triggered_at.asc(), Alert.created_at.asc()),
            }.get(order, (Alert.triggered_at.desc(), Alert.created_at.desc()))
            alerts = session.scalars(select(Alert).order_by(*order_clause).offset(offset).limit(limit)).all()
            tender_ids = [alert.tender_id for alert in alerts]
            tender_map = {
                tender.id: tender for tender in session.scalars(select(Tender).where(Tender.id.in_(tender_ids))).all()
            } if tender_ids else {}
            score_map = {
                score.tender_id: score for score in session.scalars(select(TenderScore).where(TenderScore.tender_id.in_(tender_ids))).all()
            } if tender_ids else {}
            document_stats = {
                tender_id: (count, latest_document_at)
                for tender_id, count, latest_document_at in session.execute(
                    select(Document.tender_id, func.count(Document.id), func.max(Document.downloaded_at))
                    .where(Document.tender_id.in_(tender_ids))
                    .group_by(Document.tender_id)
                ).all()
            } if tender_ids else {}
            organization_map = self._organization_by_tender(session, tender_ids)

        return [
            AlertItem(
                id=alert.id,
                tender_id=alert.tender_id,
                alert_type=alert.alert_type,
                severity=alert.severity,
                message=alert.message,
                payload_json=alert.payload_json,
                triggered_at=alert.triggered_at,
                updated_at=alert.updated_at,
                tender_external_id=tender_map.get(alert.tender_id).external_id if alert.tender_id in tender_map else None,
                tender_title=tender_map.get(alert.tender_id).title if alert.tender_id in tender_map else None,
                organization_name=organization_map.get(alert.tender_id),
                document_count=document_stats.get(alert.tender_id, (0, None))[0],
                latest_document_at=document_stats.get(alert.tender_id, (0, None))[1],
                opportunity_score=score_map.get(alert.tender_id).opportunity_score if alert.tender_id in score_map else None,
                opportunity_bucket=score_map.get(alert.tender_id).opportunity_bucket if alert.tender_id in score_map else None,
                risk_score=score_map.get(alert.tender_id).risk_score if alert.tender_id in score_map else None,
                risk_bucket=score_map.get(alert.tender_id).risk_bucket if alert.tender_id in score_map else None,
                summary=self._summary_for_alert(alert, tender_map.get(alert.tender_id), document_stats.get(alert.tender_id, (0, None))[0], organization_map.get(alert.tender_id)),
            )
            for alert in alerts
        ]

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

    def _summary_for_alert(self, alert: Alert, tender: Tender | None, document_count: int, organization_name: str | None) -> str:
        tender_part = tender.title if tender else "Tender sin titulo"
        org_part = organization_name or "organismo sin identificar"
        return f"{alert.message} | {tender_part} | {org_part} | documentos {document_count}"
