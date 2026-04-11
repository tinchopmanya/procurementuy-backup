from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime

from sqlalchemy import select

from procurement_db.models import Alert, Document, ExtractedFact, Tender, TenderScore
from worker.tender_scoring import CRITICAL_FACTS, select_best_facts


@dataclass(slots=True)
class AlertCandidate:
    alert_type: str
    severity: str
    message: str
    payload_json: dict


@dataclass(slots=True)
class RefreshAlertsResult:
    tenders_seen: int
    alerts_written: int


def parse_iso_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=UTC)


def ensure_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


def generate_tender_alerts(
    tender: Tender,
    score: TenderScore | None,
    documents: list[Document],
    facts: dict[str, ExtractedFact],
    now: datetime,
) -> list[AlertCandidate]:
    alerts: list[AlertCandidate] = []

    closing_at = ensure_utc(tender.closing_at) or parse_iso_datetime(facts.get("closing_at").fact_value if "closing_at" in facts else None)
    if closing_at is not None:
        hours_to_close = (closing_at - now).total_seconds() / 3600
        if 0 <= hours_to_close <= 72:
            severity = "high" if hours_to_close <= 24 else "medium"
            alerts.append(
                AlertCandidate(
                    alert_type="closing_at_near",
                    severity=severity,
                    message=f"El cierre del tender ocurre en {round(hours_to_close, 1)} horas",
                    payload_json={"closing_at": closing_at.isoformat(), "hours_to_close": round(hours_to_close, 1)},
                )
            )

    fecha_consultas_fact = facts.get("fecha_limite_consultas")
    fecha_consultas = parse_iso_datetime(fecha_consultas_fact.fact_value) if fecha_consultas_fact is not None else None
    if fecha_consultas is not None:
        hours_to_consultas = (fecha_consultas - now).total_seconds() / 3600
        if hours_to_consultas < 0:
            alerts.append(
                AlertCandidate(
                    alert_type="fecha_limite_consultas_vencida",
                    severity="high",
                    message="La fecha limite de consultas ya vencio",
                    payload_json={"fecha_limite_consultas": fecha_consultas.isoformat(), "hours_overdue": round(abs(hours_to_consultas), 1)},
                )
            )
        elif hours_to_consultas <= 48:
            alerts.append(
                AlertCandidate(
                    alert_type="fecha_limite_consultas_cercana",
                    severity="medium",
                    message=f"La fecha limite de consultas ocurre en {round(hours_to_consultas, 1)} horas",
                    payload_json={"fecha_limite_consultas": fecha_consultas.isoformat(), "hours_to_deadline": round(hours_to_consultas, 1)},
                )
            )

    if score is not None:
        if score.risk_bucket == "high":
            alerts.append(
                AlertCandidate(
                    alert_type="risk_score_high",
                    severity="high",
                    message=f"El tender tiene risk score alto ({score.risk_score})",
                    payload_json={"risk_score": score.risk_score, "risk_bucket": score.risk_bucket},
                )
            )
        if score.opportunity_bucket == "high":
            alerts.append(
                AlertCandidate(
                    alert_type="opportunity_score_high",
                    severity="medium",
                    message=f"El tender tiene opportunity score alto ({score.opportunity_score})",
                    payload_json={"opportunity_score": score.opportunity_score, "opportunity_bucket": score.opportunity_bucket},
                )
            )

    if not documents:
        alerts.append(
            AlertCandidate(
                alert_type="documents_missing",
                severity="high",
                message="El tender no tiene documentos asociados",
                payload_json={"document_count": 0},
            )
        )

    missing_critical = sorted(CRITICAL_FACTS.difference(facts.keys()))
    if missing_critical:
        alerts.append(
            AlertCandidate(
                alert_type="critical_facts_incomplete",
                severity="medium",
                message=f"Faltan facts criticos: {', '.join(missing_critical)}",
                payload_json={"missing_facts": missing_critical, "present_count": len(CRITICAL_FACTS) - len(missing_critical)},
            )
        )

    for fact_name, threshold, label in [
        ("multa_diaria_pct", 1.0, "multa diaria"),
        ("garantia_mantenimiento_oferta", 1.0, "garantia de mantenimiento"),
        ("garantia_cumplimiento", 5.0, "garantia de cumplimiento"),
    ]:
        fact = facts.get(fact_name)
        if fact is not None and fact.fact_value_num is not None and fact.fact_value_num >= threshold:
            alerts.append(
                AlertCandidate(
                    alert_type=f"{fact_name}_high",
                    severity="medium",
                    message=f"{label.capitalize()} por encima de umbral ({fact.fact_value})",
                    payload_json={"fact_name": fact_name, "fact_value": fact.fact_value, "fact_value_num": fact.fact_value_num, "unit": fact.unit, "threshold": threshold},
                )
            )

    return alerts


class RefreshAlertsService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager

    def run(self, limit: int | None = None, now: datetime | None = None) -> RefreshAlertsResult:
        now = now or datetime.now(UTC)
        with self._session_manager.session() as session:
            query = select(Tender).order_by(Tender.published_at.desc(), Tender.created_at.desc())
            if limit is not None:
                query = query.limit(limit)
            tenders = session.scalars(query).all()

            alerts_written = 0
            for tender in tenders:
                documents = session.scalars(select(Document).where(Document.tender_id == tender.id)).all()
                facts = session.scalars(
                    select(ExtractedFact).join(Document, Document.id == ExtractedFact.document_id).where(Document.tender_id == tender.id)
                ).all()
                best_facts = select_best_facts(facts)
                score = session.scalar(select(TenderScore).where(TenderScore.tender_id == tender.id))

                existing_alerts = session.scalars(select(Alert).where(Alert.tender_id == tender.id)).all()
                for alert in existing_alerts:
                    session.delete(alert)
                session.flush()

                for candidate in generate_tender_alerts(tender, score, documents, best_facts, now):
                    session.add(
                        Alert(
                            tender_id=tender.id,
                            alert_type=candidate.alert_type,
                            severity=candidate.severity,
                            message=candidate.message,
                            payload_json=candidate.payload_json,
                            triggered_at=now,
                            updated_at=now,
                        )
                    )
                    alerts_written += 1

            session.commit()

        return RefreshAlertsResult(tenders_seen=len(tenders), alerts_written=alerts_written)
