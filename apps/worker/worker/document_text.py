from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from html import unescape
from io import BytesIO
import re
from typing import Protocol
from zipfile import ZipFile

from pypdf import PdfReader
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert as postgresql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from procurement_db.models import Document, DocumentPageText, IngestionRun, SourceSystem


DOCUMENT_TEXT_SOURCE_CODE = "document_text_extraction"
DOCUMENT_TEXT_SOURCE_NAME = "Document text extraction"
PDF_NATIVE_EXTRACTION_METHOD = "pdf_native_pypdf"
HTML_TEXT_EXTRACTION_METHOD = "html_text_basic"
PLAIN_TEXT_EXTRACTION_METHOD = "plain_text_basic"
DOCX_TEXT_EXTRACTION_METHOD = "docx_xml_basic"
ODT_TEXT_EXTRACTION_METHOD = "odt_xml_basic"
XLSX_TEXT_EXTRACTION_METHOD = "xlsx_xml_basic"
ODS_TEXT_EXTRACTION_METHOD = "ods_xml_basic"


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


def _decode_bytes(body: bytes | None) -> str:
    if not body:
        return ""
    for encoding in ("utf-8", "latin-1", "cp1252"):
        try:
            return body.decode(encoding)
        except UnicodeDecodeError:
            continue
    return body.decode("utf-8", errors="ignore")


def _normalize_extracted_text(text: str) -> str:
    normalized = unescape(text or "")
    normalized = re.sub(r"\r\n?", "\n", normalized)
    normalized = re.sub(r"[ \t\f\v]+", " ", normalized)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()


def _strip_html(html: str) -> str:
    without_scripts = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", html)
    with_line_breaks = re.sub(r"(?is)<br\s*/?>", "\n", without_scripts)
    with_blocks = re.sub(r"(?is)</?(p|div|li|tr|table|section|article|h[1-6])[^>]*>", "\n", with_line_breaks)
    without_tags = re.sub(r"(?is)<[^>]+>", " ", with_blocks)
    return _normalize_extracted_text(without_tags)


def _extract_xml_text(xml_bytes: bytes) -> str:
    text = _decode_bytes(xml_bytes)
    text = re.sub(r"(?is)<[^>]+>", " ", text)
    return _normalize_extracted_text(text)


def _zip_entry_texts(document: Document, *, entry_prefixes: tuple[str, ...], extraction_method: str) -> list[ExtractedPageText]:
    if not document.content_bytes:
        return []
    with ZipFile(BytesIO(document.content_bytes)) as archive:
        parts = []
        for name in sorted(archive.namelist()):
            if not any(name.startswith(prefix) for prefix in entry_prefixes):
                continue
            if not name.endswith(".xml"):
                continue
            current = _extract_xml_text(archive.read(name))
            if current:
                parts.append(current)
    joined = _normalize_extracted_text("\n\n".join(parts))
    if not joined:
        return []
    return [ExtractedPageText(page_number=1, text_content=joined, extraction_method=extraction_method)]


class BasicHtmlTextExtractor:
    def extract_pages(self, document: Document) -> list[ExtractedPageText]:
        text = _strip_html(_decode_bytes(document.content_bytes))
        if not text:
            return []
        return [ExtractedPageText(page_number=1, text_content=text, extraction_method=HTML_TEXT_EXTRACTION_METHOD)]


class PlainTextExtractor:
    def extract_pages(self, document: Document) -> list[ExtractedPageText]:
        text = _normalize_extracted_text(_decode_bytes(document.content_bytes))
        if not text:
            return []
        return [ExtractedPageText(page_number=1, text_content=text, extraction_method=PLAIN_TEXT_EXTRACTION_METHOD)]


class DocxTextExtractor:
    def extract_pages(self, document: Document) -> list[ExtractedPageText]:
        return _zip_entry_texts(
            document,
            entry_prefixes=("word/document", "word/header", "word/footer"),
            extraction_method=DOCX_TEXT_EXTRACTION_METHOD,
        )


class OdtTextExtractor:
    def extract_pages(self, document: Document) -> list[ExtractedPageText]:
        return _zip_entry_texts(document, entry_prefixes=("content.xml",), extraction_method=ODT_TEXT_EXTRACTION_METHOD)


class XlsxTextExtractor:
    def extract_pages(self, document: Document) -> list[ExtractedPageText]:
        return _zip_entry_texts(
            document,
            entry_prefixes=("xl/sharedStrings", "xl/worksheets", "xl/workbook"),
            extraction_method=XLSX_TEXT_EXTRACTION_METHOD,
        )


class OdsTextExtractor:
    def extract_pages(self, document: Document) -> list[ExtractedPageText]:
        return _zip_entry_texts(document, entry_prefixes=("content.xml",), extraction_method=ODS_TEXT_EXTRACTION_METHOD)


def extraction_kind_for_document(document: Document) -> str | None:
    mime_type = (document.mime_type or "").lower()
    file_name = document.file_name.lower()
    if mime_type == "application/pdf" or file_name.endswith(".pdf"):
        return "pdf"
    if mime_type == "text/html" or file_name.endswith((".html", ".htm")):
        return "html"
    if mime_type == "text/plain" or file_name.endswith(".txt"):
        return "plain"
    if mime_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document" or file_name.endswith(".docx"):
        return "docx"
    if mime_type == "application/vnd.oasis.opendocument.text" or file_name.endswith(".odt"):
        return "odt"
    if mime_type == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" or file_name.endswith(".xlsx"):
        return "xlsx"
    if mime_type == "application/vnd.oasis.opendocument.spreadsheet" or file_name.endswith(".ods"):
        return "ods"
    return None


class ExtractDocumentTextService:
    def __init__(self, session_manager, extractor: NativePdfExtractor | None = None) -> None:
        self._session_manager = session_manager
        self._extractor = extractor or PypdfNativeTextExtractor()
        self._html_extractor = BasicHtmlTextExtractor()
        self._plain_text_extractor = PlainTextExtractor()
        self._docx_extractor = DocxTextExtractor()
        self._odt_extractor = OdtTextExtractor()
        self._xlsx_extractor = XlsxTextExtractor()
        self._ods_extractor = OdsTextExtractor()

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
                    extraction_kind = extraction_kind_for_document(document)
                    if extraction_kind is None:
                        document.text_extraction_status = "skipped_non_pdf"
                        document.text_extracted_at = datetime.now(UTC)
                        document.text_extraction_error = None
                        continue

                    try:
                        extracted_pages = self._extract_pages(document, extraction_kind)
                        with session.begin_nested():
                            self._persist_extracted_pages(session, document, extracted_pages)
                    except Exception as exc:
                        document.text_extraction_status = "failed"
                        document.text_extracted_at = datetime.now(UTC)
                        document.text_extraction_error = str(exc)
                        session.flush()
                        continue

                    if not extracted_pages:
                        document.text_extraction_status = "no_native_text"
                        document.text_extracted_at = datetime.now(UTC)
                        document.text_extraction_error = None
                        continue
                    pages_written += len(extracted_pages)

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

    def _extract_pages(self, document: Document, extraction_kind: str) -> list[ExtractedPageText]:
        if extraction_kind == "pdf":
            return self._extractor.extract_pages(document)
        if extraction_kind == "html":
            return self._html_extractor.extract_pages(document)
        if extraction_kind == "plain":
            return self._plain_text_extractor.extract_pages(document)
        if extraction_kind == "docx":
            return self._docx_extractor.extract_pages(document)
        if extraction_kind == "odt":
            return self._odt_extractor.extract_pages(document)
        if extraction_kind == "xlsx":
            return self._xlsx_extractor.extract_pages(document)
        if extraction_kind == "ods":
            return self._ods_extractor.extract_pages(document)
        return []

    def _persist_extracted_pages(self, session, document: Document, extracted_pages: list[ExtractedPageText]) -> None:
        page_numbers = [page.page_number for page in extracted_pages]
        if not extracted_pages:
            session.execute(delete(DocumentPageText).where(DocumentPageText.document_id == document.id))
            session.flush()
            return

        page_rows = [
            {
                "document_id": document.id,
                "page_number": page.page_number,
                "text_content": page.text_content,
                "extraction_method": page.extraction_method,
            }
            for page in extracted_pages
        ]
        statement = self._build_page_upsert_statement(session, page_rows)
        if statement is None:
            session.execute(delete(DocumentPageText).where(DocumentPageText.document_id == document.id))
            session.add_all(
                [
                    DocumentPageText(
                        document_id=row["document_id"],
                        page_number=row["page_number"],
                        text_content=row["text_content"],
                        extraction_method=row["extraction_method"],
                    )
                    for row in page_rows
                ]
            )
        else:
            session.execute(statement)

        stale_pages = delete(DocumentPageText).where(DocumentPageText.document_id == document.id)
        if page_numbers:
            stale_pages = stale_pages.where(DocumentPageText.page_number.not_in(page_numbers))
        session.execute(stale_pages)
        session.flush()

    def _build_page_upsert_statement(self, session, page_rows: list[dict[str, object]]):
        table = DocumentPageText.__table__
        bind = session.get_bind()
        if bind is None:
            return None
        dialect_name = bind.dialect.name
        if dialect_name == "postgresql":
            statement = postgresql_insert(table).values(page_rows)
        elif dialect_name == "sqlite":
            statement = sqlite_insert(table).values(page_rows)
        else:
            return None
        return statement.on_conflict_do_update(
            index_elements=[table.c.document_id, table.c.page_number],
            set_={
                "text_content": statement.excluded.text_content,
                "extraction_method": statement.excluded.extraction_method,
            },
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
