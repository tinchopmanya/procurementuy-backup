from __future__ import annotations

import uuid

from sqlalchemy import desc, select

from app.schemas.tender import TenderDocumentItem, TenderListItem
from procurement_db.models import Document, Tender


class TenderQueryService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager

    def list_tenders(self, limit: int = 50) -> list[TenderListItem]:
        with self._session_manager.session() as session:
            tenders = session.scalars(
                select(Tender).order_by(desc(Tender.published_at), desc(Tender.created_at)).limit(limit)
            ).all()

        return [
            TenderListItem(
                id=tender.id,
                external_id=tender.external_id,
                title=tender.title,
                summary=tender.summary,
                status=tender.status,
                published_at=tender.published_at,
                closing_at=tender.closing_at,
                procurement_method=tender.procurement_method,
                source_record_id=tender.source_record_id,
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
            )
            for document in documents
        ]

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
