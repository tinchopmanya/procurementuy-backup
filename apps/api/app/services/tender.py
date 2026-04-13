from __future__ import annotations

import uuid
from pathlib import PurePosixPath
from urllib.parse import urlparse

from sqlalchemy import desc, func, select

from app.schemas.tender import TenderDocumentItem, TenderListItem
from app.services.supplier import collect_tender_enrichment_map
from procurement_db.models import Alert, Document, ExtractedFact, Tender, TenderScore, WorkflowTask


def _extension_from(file_name: str, source_url: str) -> str:
    candidate = file_name or PurePosixPath(urlparse(source_url).path).name
    return PurePosixPath(candidate).suffix.lower().lstrip(".") or "unknown"


def _source_domain(source_url: str) -> str:
    return urlparse(source_url).netloc or "unknown"


class TenderQueryService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager

    def list_tenders(self, limit: int = 50, offset: int = 0, order: str = "published_desc") -> list[TenderListItem]:
        with self._session_manager.session() as session:
            order_clause = {
                "published_asc": (Tender.published_at.asc(), Tender.created_at.asc()),
                "created_desc": (Tender.created_at.desc(),),
                "created_asc": (Tender.created_at.asc(),),
            }.get(order, (Tender.published_at.desc(), Tender.created_at.desc()))
            tenders = session.scalars(select(Tender).order_by(*order_clause).offset(offset).limit(limit)).all()
            tender_ids = [tender.id for tender in tenders]

            document_stats = {
                tender_id: (count, latest_document_at)
                for tender_id, count, latest_document_at in session.execute(
                    select(Document.tender_id, func.count(Document.id), func.max(Document.downloaded_at))
                    .where(Document.tender_id.in_(tender_ids))
                    .group_by(Document.tender_id)
                ).all()
            } if tender_ids else {}
            fact_counts = {
                tender_id: count
                for tender_id, count in session.execute(
                    select(Document.tender_id, func.count(ExtractedFact.id))
                    .join(ExtractedFact, ExtractedFact.document_id == Document.id)
                    .where(Document.tender_id.in_(tender_ids))
                    .group_by(Document.tender_id)
                ).all()
            } if tender_ids else {}
            alert_counts = {
                tender_id: count
                for tender_id, count in session.execute(
                    select(Alert.tender_id, func.count(Alert.id)).where(Alert.tender_id.in_(tender_ids)).group_by(Alert.tender_id)
                ).all()
            } if tender_ids else {}
            task_counts = {
                tender_id: count
                for tender_id, count in session.execute(
                    select(WorkflowTask.tender_id, func.count(WorkflowTask.id))
                    .where(WorkflowTask.tender_id.in_(tender_ids))
                    .group_by(WorkflowTask.tender_id)
                ).all()
            } if tender_ids else {}
            scores = {
                score.tender_id: score
                for score in session.scalars(select(TenderScore).where(TenderScore.tender_id.in_(tender_ids))).all()
            } if tender_ids else {}
            organization_facts = self._load_organization_facts(session, tender_ids)
            enrichment = collect_tender_enrichment_map(session, tender_ids)

        return [
            TenderListItem(
                id=tender.id,
                external_id=tender.external_id,
                title=tender.title,
                summary=tender.summary,
                status=tender.status,
                published_at=tender.published_at,
                closing_at=tender.closing_at,
                created_at=tender.created_at,
                procurement_method=tender.procurement_method,
                source_record_id=tender.source_record_id,
                organization_name=organization_facts.get(tender.id),
                document_count=document_stats.get(tender.id, (0, None))[0],
                facts_count=fact_counts.get(tender.id, 0),
                alerts_count=alert_counts.get(tender.id, 0),
                tasks_count=task_counts.get(tender.id, 0),
                latest_document_at=document_stats.get(tender.id, (0, None))[1],
                scored_at=scores.get(tender.id).scored_at if tender.id in scores else None,
                opportunity_bucket=scores.get(tender.id).opportunity_bucket if tender.id in scores else None,
                risk_bucket=scores.get(tender.id).risk_bucket if tender.id in scores else None,
                primary_supplier_tax_id=(enrichment.get(tender.id, {}).get("suppliers") or [{}])[0].get("tax_id"),
                primary_supplier_name=(enrichment.get(tender.id, {}).get("suppliers") or [{}])[0].get("name"),
                amount_reference=enrichment.get(tender.id, {}).get("amount_reference"),
                amount_currency=enrichment.get(tender.id, {}).get("amount_currency"),
                amount_uyu=enrichment.get(tender.id, {}).get("amount_uyu"),
                amount_uyu_rate_date=enrichment.get(tender.id, {}).get("amount_uyu_rate_date").isoformat() if enrichment.get(tender.id, {}).get("amount_uyu_rate_date") else None,
                tcr_signal_count=len(enrichment.get(tender.id, {}).get("tcr_signals", [])),
            )
            for tender in tenders
        ]

    def list_tender_documents(self, tender_id_or_external_id: str) -> list[TenderDocumentItem]:
        with self._session_manager.session() as session:
            tender = self._get_tender(session, tender_id_or_external_id)
            documents = session.scalars(
                select(Document).where(Document.tender_id == tender.id).order_by(desc(Document.downloaded_at), desc(Document.created_at))
            ).all()

        return [
            TenderDocumentItem(
                id=document.id,
                tender_id=document.tender_id,
                document_type=document.document_type,
                file_name=document.file_name,
                title=document.title,
                source_url=document.source_url,
                storage_path=document.storage_path,
                sha256=document.sha256,
                mime_type=document.mime_type,
                downloaded_at=document.downloaded_at,
                created_at=document.created_at,
                file_size_bytes=len(document.content_bytes or b"") if document.content_bytes is not None else None,
                file_extension=_extension_from(document.file_name, document.source_url),
                source_domain=_source_domain(document.source_url),
                text_extraction_status=document.text_extraction_status,
                text_extracted_at=document.text_extracted_at,
                download_url=f"/api/v1/documents/{document.id}/download",
                metadata_json=document.metadata_json or {},
            )
            for document in documents
        ]

    def _load_organization_facts(self, session, tender_ids: list[uuid.UUID]) -> dict[uuid.UUID, str]:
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
