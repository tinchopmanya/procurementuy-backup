from __future__ import annotations

import uuid

from sqlalchemy import select

from app.schemas.document_text import DocumentTextPageItem, DocumentTextResponse
from procurement_db.models import Document, DocumentPageText


class DocumentTextQueryService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager

    def get_document_text(self, document_id: str) -> DocumentTextResponse:
        with self._session_manager.session() as session:
            document = self._get_document(session, document_id)
            pages = session.scalars(
                select(DocumentPageText)
                .where(DocumentPageText.document_id == document.id)
                .order_by(DocumentPageText.page_number.asc())
            ).all()

        return DocumentTextResponse(
            document_id=document.id,
            document_type=document.document_type,
            file_name=document.file_name,
            text_extraction_status=document.text_extraction_status,
            text_extracted_at=document.text_extracted_at,
            pages=[
                DocumentTextPageItem(
                    page_number=page.page_number,
                    text_content=page.text_content,
                    extraction_method=page.extraction_method,
                    metadata_json=page.metadata_json or {},
                )
                for page in pages
            ],
        )

    def _get_document(self, session, document_id: str) -> Document:
        try:
            document_uuid = uuid.UUID(document_id)
        except ValueError as exc:
            raise LookupError("document not found") from exc

        document = session.scalar(select(Document).where(Document.id == document_uuid))
        if document is None:
            raise LookupError("document not found")
        return document
