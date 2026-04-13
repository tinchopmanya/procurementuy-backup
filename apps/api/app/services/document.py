from __future__ import annotations

import uuid
from pathlib import PurePosixPath
from urllib.parse import urlparse

from app.schemas.document import DocumentMetadataResponse
from procurement_db.models import Document
from sqlalchemy import select


def _extension_from(file_name: str, source_url: str) -> str:
    candidate = file_name or PurePosixPath(urlparse(source_url).path).name
    return PurePosixPath(candidate).suffix.lower().lstrip(".") or "unknown"


def _source_domain(source_url: str) -> str:
    return urlparse(source_url).netloc or "unknown"


class DocumentQueryService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager

    def get_document(self, document_id: str) -> DocumentMetadataResponse:
        with self._session_manager.session() as session:
            document = self._get_document_model(session, document_id)

        return self._to_metadata(document)

    def get_document_bytes(self, document_id: str) -> tuple[DocumentMetadataResponse, bytes]:
        with self._session_manager.session() as session:
            document = self._get_document_model(session, document_id)
            body = document.content_bytes
        if body is None:
            raise LookupError("document binary not found")
        return self._to_metadata(document), body

    def _to_metadata(self, document: Document) -> DocumentMetadataResponse:
        return DocumentMetadataResponse(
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
            text_extraction_status=document.text_extraction_status,
            text_extracted_at=document.text_extracted_at,
            text_extraction_error=document.text_extraction_error,
            file_size_bytes=len(document.content_bytes or b""),
            file_extension=_extension_from(document.file_name, document.source_url),
            source_domain=_source_domain(document.source_url),
            download_url=f"/api/v1/documents/{document.id}/download",
            metadata_json=document.metadata_json or {},
        )

    def _get_document_model(self, session, document_id: str) -> Document:
        try:
            document_uuid = uuid.UUID(document_id)
        except ValueError as exc:
            raise LookupError("document not found") from exc
        document = session.scalar(select(Document).where(Document.id == document_uuid))
        if document is None:
            raise LookupError("document not found")
        return document
