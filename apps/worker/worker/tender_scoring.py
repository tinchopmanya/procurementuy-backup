from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime

from sqlalchemy import select

from procurement_db.models import Document, ExtractedFact, Tender, TenderScore


TENDER_SCORER_NAME = "deterministic_tender_score_v1"
CRITICAL_FACTS = {"nro_licitacion", "organismo", "closing_at", "procurement_method"}


@dataclass(slots=True)
class ScoreReason:
    kind: str
    signal: str
    effect: str
    points: float
    detail: str


@dataclass(slots=True)
class TenderScoreResult:
    scorer_name: str
    opportunity_score: float
    opportunity_bucket: str
    risk_score: float
    risk_bucket: str
    reasons: list[ScoreReason]


@dataclass(slots=True)
class ScoringRunResult:
    tenders_seen: int
    scores_written: int


def clamp_score(value: float) -> float:
    return max(0.0, min(100.0, round(value, 2)))


def bucketize(score: float) -> str:
    if score >= 70:
        return "high"
    if score >= 40:
        return "medium"
    return "low"


def select_best_facts(facts: list[ExtractedFact]) -> dict[str, ExtractedFact]:
    best: dict[str, ExtractedFact] = {}
    for fact in facts:
        current = best.get(fact.fact_name)
        if current is None:
            best[fact.fact_name] = fact
            continue
        current_key = (-current.confidence, str(current.document_id), current.page_from)
        candidate_key = (-fact.confidence, str(fact.document_id), fact.page_from)
        if candidate_key < current_key:
            best[fact.fact_name] = fact
    return best


def compute_tender_score(tender: Tender, documents: list[Document], facts: dict[str, ExtractedFact]) -> TenderScoreResult:
    reasons: list[ScoreReason] = []
    opportunity = 0.0
    risk = 0.0

    document_count = len(documents)
    if document_count > 0:
        opportunity += 20.0
        reasons.append(ScoreReason("opportunity", "documents", "increase", 20.0, f"{document_count} documentos disponibles"))
    else:
        risk += 25.0
        reasons.append(ScoreReason("risk", "documents", "increase", 25.0, "sin documentos asociados"))

    critical_found = sum(1 for fact_name in CRITICAL_FACTS if fact_name in facts)
    coverage_points = round((critical_found / len(CRITICAL_FACTS)) * 40.0, 2)
    opportunity += coverage_points
    reasons.append(
        ScoreReason("opportunity", "critical_fact_coverage", "increase", coverage_points, f"{critical_found}/{len(CRITICAL_FACTS)} facts criticos presentes")
    )
    missing_points = round(((len(CRITICAL_FACTS) - critical_found) / len(CRITICAL_FACTS)) * 20.0, 2)
    if missing_points > 0:
        risk += missing_points
        reasons.append(
            ScoreReason("risk", "critical_fact_coverage", "increase", missing_points, f"{len(CRITICAL_FACTS) - critical_found} facts criticos faltantes")
        )

    if "criterio_precio" in facts:
        opportunity += 10.0
        reasons.append(ScoreReason("opportunity", "criterio_precio", "increase", 10.0, f"criterio claro: {facts['criterio_precio'].fact_value}"))

    method_fact = facts.get("procurement_method")
    if method_fact is not None:
        method = method_fact.fact_value
        if method == "licitacion publica":
            opportunity += 10.0
            reasons.append(ScoreReason("opportunity", "procurement_method", "increase", 10.0, "licitacion publica"))
        elif method in {"licitacion abreviada", "concurso de precios"}:
            opportunity += 5.0
            reasons.append(ScoreReason("opportunity", "procurement_method", "increase", 5.0, method))
        elif method == "compra directa":
            risk += 5.0
            reasons.append(ScoreReason("risk", "procurement_method", "increase", 5.0, "compra directa"))

    multa_fact = facts.get("multa_diaria_pct")
    if multa_fact is not None:
        multa = multa_fact.fact_value_num or 0.0
        multa_points = 10.0 if multa >= 1.0 else 5.0
        risk += multa_points
        reasons.append(ScoreReason("risk", "multa_diaria_pct", "increase", multa_points, f"multa diaria {multa_fact.fact_value}"))

    for fact_name, label, points in [
        ("garantia_mantenimiento_oferta", "garantia de mantenimiento", 10.0),
        ("garantia_cumplimiento", "garantia de cumplimiento", 15.0),
    ]:
        fact = facts.get(fact_name)
        if fact is not None:
            risk += points
            reasons.append(ScoreReason("risk", fact_name, "increase", points, f"{label}: {fact.fact_value}"))

    plazo_fact = facts.get("plazo_entrega")
    if plazo_fact is not None:
        opportunity += 10.0
        reasons.append(ScoreReason("opportunity", "plazo_entrega", "increase", 10.0, f"plazo explicitado: {plazo_fact.fact_value}"))
        if plazo_fact.unit == "dias_corridos" and (plazo_fact.fact_value_num or 0.0) <= 15.0:
            risk += 10.0
            reasons.append(ScoreReason("risk", "plazo_entrega", "increase", 10.0, f"plazo corto: {plazo_fact.fact_value}"))

    fecha_consultas = facts.get("fecha_limite_consultas")
    if fecha_consultas is not None:
        opportunity += 10.0
        reasons.append(ScoreReason("opportunity", "fecha_limite_consultas", "increase", 10.0, "fecha limite de consultas disponible"))
    else:
        risk += 5.0
        reasons.append(ScoreReason("risk", "fecha_limite_consultas", "increase", 5.0, "sin fecha limite de consultas"))

    opportunity_score = clamp_score(opportunity)
    risk_score = clamp_score(risk)
    return TenderScoreResult(
        scorer_name=TENDER_SCORER_NAME,
        opportunity_score=opportunity_score,
        opportunity_bucket=bucketize(opportunity_score),
        risk_score=risk_score,
        risk_bucket=bucketize(risk_score),
        reasons=reasons,
    )


class ScoreTendersService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager

    def run(self, limit: int | None = None) -> ScoringRunResult:
        with self._session_manager.session() as session:
            query = select(Tender).order_by(Tender.published_at.desc(), Tender.created_at.desc())
            if limit is not None:
                query = query.limit(limit)
            tenders = session.scalars(query).all()

            scores_written = 0
            for tender in tenders:
                documents = session.scalars(select(Document).where(Document.tender_id == tender.id)).all()
                facts = session.scalars(
                    select(ExtractedFact)
                    .join(Document, Document.id == ExtractedFact.document_id)
                    .where(Document.tender_id == tender.id)
                ).all()
                best_facts = select_best_facts(facts)
                score_result = compute_tender_score(tender, documents, best_facts)

                score = session.scalar(select(TenderScore).where(TenderScore.tender_id == tender.id))
                if score is None:
                    score = TenderScore(tender_id=tender.id, scorer_name=score_result.scorer_name, opportunity_score=0.0, opportunity_bucket="low", risk_score=0.0, risk_bucket="low", reasons_json=[], scored_at=datetime.now(UTC))
                    session.add(score)

                score.scorer_name = score_result.scorer_name
                score.opportunity_score = score_result.opportunity_score
                score.opportunity_bucket = score_result.opportunity_bucket
                score.risk_score = score_result.risk_score
                score.risk_bucket = score_result.risk_bucket
                score.reasons_json = [asdict(reason) for reason in score_result.reasons]
                score.scored_at = datetime.now(UTC)
                scores_written += 1

            session.commit()

        return ScoringRunResult(tenders_seen=len(tenders), scores_written=scores_written)
