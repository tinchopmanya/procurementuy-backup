from __future__ import annotations

import uuid

from sqlalchemy import select

from app.schemas.fact import ExtractedFactItem
from procurement_db.models import Document, ExtractedFact, Tender


class FactQueryService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager

    def list_document_facts(self, document_id: str) -> list[ExtractedFactItem]:
        with self._session_manager.session() as session:
            document_uuid = self._parse_uuid(document_id, "document not found")
            document = session.scalar(select(Document).where(Document.id == document_uuid))
            if document is None:
                raise LookupError("document not found")
            facts = session.scalars(
                select(ExtractedFact)
                .where(ExtractedFact.document_id == document.id)
                .order_by(ExtractedFact.fact_name.asc())
            ).all()
        return [self._to_item(fact) for fact in facts]

    def list_tender_facts(self, tender_id_or_external_id: str) -> list[ExtractedFactItem]:
        with self._session_manager.session() as session:
            tender = self._get_tender(session, tender_id_or_external_id)
            facts = session.scalars(
                select(ExtractedFact)
                .join(Document, Document.id == ExtractedFact.document_id)
                .where(Document.tender_id == tender.id)
                .order_by(ExtractedFact.fact_name.asc(), ExtractedFact.document_id.asc())
            ).all()
        return [self._to_item(fact) for fact in facts]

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

    def _parse_uuid(self, value: str, error_message: str) -> uuid.UUID:
        try:
            return uuid.UUID(value)
        except ValueError as exc:
            raise LookupError(error_message) from exc

    def _to_item(self, fact: ExtractedFact) -> ExtractedFactItem:
        return ExtractedFactItem(
            id=fact.id,
            document_id=fact.document_id,
            fact_name=fact.fact_name,
            fact_value=fact.fact_value,
            fact_value_text=fact.fact_value_text,
            fact_value_num=fact.fact_value_num,
            unit=fact.unit,
            source_snippet=fact.source_snippet,
            page_from=fact.page_from,
            page_to=fact.page_to,
            confidence=fact.confidence,
            extractor_name=fact.extractor_name,
        )
