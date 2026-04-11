from __future__ import annotations

from sqlalchemy import desc, select

from app.schemas.alert import AlertItem
from procurement_db.models import Alert


class AlertQueryService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager

    def list_alerts(self, limit: int = 100) -> list[AlertItem]:
        with self._session_manager.session() as session:
            alerts = session.scalars(
                select(Alert).order_by(desc(Alert.triggered_at), desc(Alert.created_at)).limit(limit)
            ).all()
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
            )
            for alert in alerts
        ]
