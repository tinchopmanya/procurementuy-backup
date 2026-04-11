from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from io import BytesIO
from typing import Protocol

from pypdf import PdfReader
from sqlalchemy import select

from procurement_db.models import Document, DocumentPageText, IngestionRun, SourceSystem


DOCUMENT_TEXT_SOURCE_CODE = "document_text_extraction"
DOCUMENT_TEXT_SOURCE_NAME = "Document text extraction"
PDF_NATIVE_EXTRACTION_METHOD = "pdf_native_pypdf"


@dataclass(slots=True)
class ExtractedPageText:
    page_number: int
    text_content: str
    extraction_method: str


@dataclass(slots=True)
class DocumentTextExtractionResult:
    ingestion_run_id: str
    documents_seen: int
    documents_extracted: int
    pages_written: int


class NativePdfExtractor(Protocol):
    def extract_pages(self, document: Document) -> list[ExtractedPageText]: ...


class PypdfNativeTextExtractor:
    def extract_pages(self, document: Document) -> list[ExtractedPageText]:
        if not document.content_bytes:
            return []

        reader = PdfReader(BytesIO(document.content_bytes))
        pages: list[ExtractedPageText] = []
        for page_number, page in enumerate(reader.pages, start=1):
            page_text = (page.extract_text() or "").strip()
            if not page_text:
                continue
            pages.append(
                ExtractedPageText(
                    page_number=page_number,
                    text_content=page_text,
                    extraction_method=PDF_NATIVE_EXTRACTION_METHOD,
                )
            )
        return pages


def is_native_pdf_candidate(document: Document) -> bool:
    mime_type = (document.mime_type or "").lower()
    file_name = document.file_name.lower()
    return mime_type == "application/pdf" or file_name.endswith(".pdf")


class ExtractDocumentTextService:
    def __init__(self, session_manager, extractor: NativePdfExtractor | None = None) -> None:
        self._session_manager = session_manager
        self._extractor = extractor or PypdfNativeTextExtractor()

    def run(self, limit: int | None = None) -> DocumentTextExtractionResult:
        with self._session_manager.session() as session:
            source_system = self._ensure_source_system(session)
            run = IngestionRun(
                source_system_id=source_system.id,
                status="running",
                started_at=datetime.now(UTC),
                metadata_json={"source_code": source_system.code, "target": "documents"},
            )
            session.add(run)
            session.commit()

            try:
                query = select(Document).order_by(Document.downloaded_at.desc(), Document.created_at.desc())
                if limit is not None:
                    query = query.limit(limit)
                documents = session.scalars(query).all()

                documents_extracted = 0
                pages_written = 0

                for document in documents:
                    if not is_native_pdf_candidate(document):
                        document.text_extraction_status = "skipped_non_pdf"
                        document.text_extracted_at = datetime.now(UTC)
                        document.text_extraction_error = None
                        continue

                    try:
                        extracted_pages = self._extractor.extract_pages(document)
                    except Exception as exc:
                        document.text_extraction_status = "failed"
                        document.text_extracted_at = datetime.now(UTC)
                        document.text_extraction_error = str(exc)
                        continue

                    existing_pages = session.scalars(
                        select(DocumentPageText).where(DocumentPageText.document_id == document.id)
                    ).all()
                    for page in existing_pages:
                        session.delete(page)
                    session.flush()

                    if not extracted_pages:
                        document.text_extraction_status = "no_native_text"
                        document.text_extracted_at = datetime.now(UTC)
                        document.text_extraction_error = None
                        continue

                    for page in extracted_pages:
                        session.add(
                            DocumentPageText(
                                document_id=document.id,
                                page_number=page.page_number,
                                text_content=page.text_content,
                                extraction_method=page.extraction_method,
                            )
                        )
                        pages_written += 1

                    document.text_extraction_status = "completed"
                    document.text_extracted_at = datetime.now(UTC)
                    document.text_extraction_error = None
                    documents_extracted += 1

                run.status = "completed"
                run.finished_at = datetime.now(UTC)
                run.records_seen = len(documents)
                run.records_written = pages_written
                run.metadata_json = {
                    **run.metadata_json,
                    "documents_extracted": documents_extracted,
                }
                session.commit()
            except Exception as exc:
                run.status = "failed"
                run.finished_at = datetime.now(UTC)
                run.error_summary = str(exc)
                session.commit()
                raise

        return DocumentTextExtractionResult(
            ingestion_run_id=str(run.id),
            documents_seen=run.records_seen,
            documents_extracted=run.metadata_json.get("documents_extracted", 0),
            pages_written=run.records_written,
        )

    def _ensure_source_system(self, session) -> SourceSystem:
        source_system = session.scalar(select(SourceSystem).where(SourceSystem.code == DOCUMENT_TEXT_SOURCE_CODE))
        if source_system is None:
            source_system = SourceSystem(
                code=DOCUMENT_TEXT_SOURCE_CODE,
                name=DOCUMENT_TEXT_SOURCE_NAME,
                base_url="postgresql://documents",
                active=True,
            )
            session.add(source_system)
            session.flush()
        return source_system
