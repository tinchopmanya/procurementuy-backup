from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from html import unescape
from io import BytesIO
import os
from pathlib import PurePosixPath
import re
import shutil
import subprocess
import tempfile
from typing import Protocol
from zipfile import BadZipFile, ZipFile

from pypdf import PdfReader
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert as postgresql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from procurement_db.models import Document, DocumentPageText, IngestionRun, SourceSystem
from procurement_utils.document_targeting import archive_entry_priority_key, classify_document_targeting, document_priority_sort_key


DOCUMENT_TEXT_SOURCE_CODE = "document_text_extraction"
DOCUMENT_TEXT_SOURCE_NAME = "Document text extraction"
PDF_NATIVE_EXTRACTION_METHOD = "pdf_native_pypdf"
HTML_TEXT_EXTRACTION_METHOD = "html_text_basic"
PLAIN_TEXT_EXTRACTION_METHOD = "plain_text_basic"
DOCX_TEXT_EXTRACTION_METHOD = "docx_xml_basic"
ODT_TEXT_EXTRACTION_METHOD = "odt_xml_basic"
XLSX_TEXT_EXTRACTION_METHOD = "xlsx_xml_basic"
ODS_TEXT_EXTRACTION_METHOD = "ods_xml_basic"
RTF_TEXT_EXTRACTION_METHOD = "rtf_text_basic"
DOC_BINARY_TEXT_EXTRACTION_METHOD = "doc_binary_strings_basic"
XLS_BINARY_TEXT_EXTRACTION_METHOD = "xls_binary_strings_basic"
ZIP_ARCHIVE_TEXT_EXTRACTION_METHOD = "zip_archive_embedded"
RAR_ARCHIVE_TEXT_EXTRACTION_METHOD = "rar_archive_embedded"
SEVEN_Z_ARCHIVE_TEXT_EXTRACTION_METHOD = "7z_archive_embedded"
ARCHIVE_ENTRY_LIMIT = 24
ARCHIVE_ENTRY_MAX_BYTES = 8 * 1024 * 1024
ARCHIVE_TEXT_EXTENSIONS = {
    ".pdf",
    ".txt",
    ".html",
    ".htm",
    ".doc",
    ".docx",
    ".xls",
    ".xlsx",
    ".odt",
    ".ods",
    ".rtf",
}
@dataclass(slots=True)
class ExtractedPageText:
    page_number: int
    text_content: str
    extraction_method: str
    metadata_json: dict | None = None


@dataclass(slots=True)
class DocumentTextExtractionResult:
    ingestion_run_id: str
    documents_seen: int
    documents_extracted: int
    pages_written: int


@dataclass(slots=True)
class ExtractionAttempt:
    pages: list[ExtractedPageText]
    status: str
    error_summary: str | None = None
    metadata_json: dict | None = None


@dataclass(slots=True)
class SelectedArchiveEntry:
    entry_name: str
    entry_ext: str
    entry_rank: int
    targeting_bucket: str
    targeting_reasons: list[str]
    resolution_classification: str | None = None
    resolution_reason: str | None = None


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


def _extract_binary_strings(body: bytes | None, *, min_chars: int = 6, max_items: int = 240) -> str:
    if not body:
        return ""

    candidates: list[str] = []
    for match in re.findall(rb"[\x20-\x7E\xA0-\xFF]{%d,}" % min_chars, body):
        text = _normalize_extracted_text(match.decode("latin-1", errors="ignore"))
        if text:
            candidates.append(text)
    for match in re.findall(rb"(?:[\x20-\x7E\xA0-\xFF]\x00){%d,}" % max(min_chars // 2, 4), body):
        text = _normalize_extracted_text(match.decode("utf-16le", errors="ignore"))
        if text:
            candidates.append(text)

    unique: list[str] = []
    seen: set[str] = set()
    for candidate in candidates:
        if candidate in seen:
            continue
        if len(candidate) > 400:
            continue
        if sum(ch.isalpha() for ch in candidate) < 3 and sum(ch.isdigit() for ch in candidate) < 8:
            continue
        if candidate.count(" ") == 0 and sum(ch.isdigit() for ch in candidate) < 8:
            continue
        seen.add(candidate)
        unique.append(candidate)
        if len(unique) >= max_items:
            break
    return _normalize_extracted_text("\n".join(unique))


def _strip_rtf(rtf_text: str) -> str:
    text = re.sub(r"\\'[0-9a-fA-F]{2}", " ", rtf_text)
    text = re.sub(r"\\par[d]? ?", "\n", text)
    text = re.sub(r"\\tab ?", " ", text)
    text = re.sub(r"\\[a-zA-Z]+-?\d* ?", " ", text)
    text = text.replace("{", " ").replace("}", " ")
    return _normalize_extracted_text(text)


def _archive_entry_priority(name: str) -> tuple[int, str]:
    return archive_entry_priority_key(name)


def extraction_kind_for_name(file_name: str | None, mime_type: str | None = None) -> str | None:
    mime = (mime_type or "").lower()
    name = (file_name or "").lower()
    if mime == "application/pdf" or name.endswith(".pdf"):
        return "pdf"
    if mime == "text/html" or name.endswith((".html", ".htm")):
        return "html"
    if mime == "text/plain" or name.endswith(".txt"):
        return "plain"
    if mime == "text/rtf" or name.endswith(".rtf"):
        return "rtf"
    if mime == "application/msword" or name.endswith(".doc"):
        return "doc"
    if mime == "application/vnd.ms-excel" or name.endswith(".xls"):
        return "xls"
    if mime == "application/vnd.openxmlformats-officedocument.wordprocessingml.document" or name.endswith(".docx"):
        return "docx"
    if mime == "application/vnd.oasis.opendocument.text" or name.endswith(".odt"):
        return "odt"
    if mime == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" or name.endswith(".xlsx"):
        return "xlsx"
    if mime == "application/vnd.oasis.opendocument.spreadsheet" or name.endswith(".ods"):
        return "ods"
    if mime == "application/zip" or name.endswith(".zip"):
        return "zip"
    if mime == "application/x-rar" or name.endswith(".rar"):
        return "rar"
    if mime == "application/x-7z-compressed" or name.endswith(".7z"):
        return "7z"
    return None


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
    return extraction_kind_for_name(document.file_name, document.mime_type)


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
                documents = session.scalars(query).all()
                documents.sort(
                    key=lambda document: document_priority_sort_key(
                        document_type=document.document_type,
                        file_name=document.file_name,
                        title=document.title,
                        metadata_json=document.metadata_json,
                        downloaded_at=document.downloaded_at,
                        created_at=document.created_at,
                    )
                )
                if limit is not None:
                    documents = documents[:limit]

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
                        attempt = self._extract_pages(document, extraction_kind)
                        with session.begin_nested():
                            self._persist_extracted_pages(session, document, attempt.pages)
                    except Exception as exc:
                        document.text_extraction_status = "failed"
                        document.text_extracted_at = datetime.now(UTC)
                        document.text_extraction_error = str(exc)
                        session.flush()
                        continue

                    if not attempt.pages:
                        document.text_extraction_status = attempt.status
                        document.text_extracted_at = datetime.now(UTC)
                        document.text_extraction_error = attempt.error_summary
                        if attempt.metadata_json:
                            document.metadata_json = {**(document.metadata_json or {}), **attempt.metadata_json}
                        continue
                    pages_written += len(attempt.pages)

                    document.text_extraction_status = attempt.status
                    document.text_extracted_at = datetime.now(UTC)
                    document.text_extraction_error = attempt.error_summary
                    if attempt.metadata_json:
                        document.metadata_json = {**(document.metadata_json or {}), **attempt.metadata_json}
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

    def _extract_pages(self, document: Document, extraction_kind: str) -> ExtractionAttempt:
        if extraction_kind == "pdf":
            pages = self._extractor.extract_pages(document)
            return ExtractionAttempt(pages=pages, status="completed" if pages else "no_native_text")
        if extraction_kind == "html":
            pages = self._html_extractor.extract_pages(document)
            return ExtractionAttempt(pages=pages, status="completed" if pages else "no_native_text")
        if extraction_kind == "plain":
            pages = self._plain_text_extractor.extract_pages(document)
            return ExtractionAttempt(pages=pages, status="completed" if pages else "no_native_text")
        if extraction_kind == "rtf":
            pages = self._extract_rtf_pages(document.file_name, document.content_bytes)
            return ExtractionAttempt(pages=pages, status="completed" if pages else "no_native_text")
        if extraction_kind == "doc":
            pages = self._extract_binary_legacy_pages(document.file_name, document.content_bytes, DOC_BINARY_TEXT_EXTRACTION_METHOD)
            return ExtractionAttempt(pages=pages, status="completed" if pages else "no_native_text")
        if extraction_kind == "docx":
            pages = self._docx_extractor.extract_pages(document)
            return ExtractionAttempt(pages=pages, status="completed" if pages else "no_native_text")
        if extraction_kind == "xls":
            pages = self._extract_binary_legacy_pages(document.file_name, document.content_bytes, XLS_BINARY_TEXT_EXTRACTION_METHOD)
            return ExtractionAttempt(pages=pages, status="completed" if pages else "no_native_text")
        if extraction_kind == "odt":
            pages = self._odt_extractor.extract_pages(document)
            return ExtractionAttempt(pages=pages, status="completed" if pages else "no_native_text")
        if extraction_kind == "xlsx":
            pages = self._xlsx_extractor.extract_pages(document)
            return ExtractionAttempt(pages=pages, status="completed" if pages else "no_native_text")
        if extraction_kind == "ods":
            pages = self._ods_extractor.extract_pages(document)
            return ExtractionAttempt(pages=pages, status="completed" if pages else "no_native_text")
        if extraction_kind == "zip":
            return self._extract_zip_archive_pages(document.file_name, document.content_bytes)
        if extraction_kind in {"rar", "7z"}:
            return self._extract_external_archive_pages(document.file_name, document.content_bytes, extraction_kind=extraction_kind)
        return ExtractionAttempt(pages=[], status="skipped_non_pdf")

    def _extract_rtf_pages(self, file_name: str | None, body: bytes | None) -> list[ExtractedPageText]:
        text = _strip_rtf(_decode_bytes(body))
        if not text:
            return []
        return [ExtractedPageText(page_number=1, text_content=text, extraction_method=RTF_TEXT_EXTRACTION_METHOD)]

    def _extract_binary_legacy_pages(self, file_name: str | None, body: bytes | None, extraction_method: str) -> list[ExtractedPageText]:
        text = _extract_binary_strings(body)
        if not text:
            return []
        return [ExtractedPageText(page_number=1, text_content=text, extraction_method=extraction_method)]

    def _extract_zip_archive_pages(self, file_name: str | None, body: bytes | None) -> ExtractionAttempt:
        if not body:
            return ExtractionAttempt(pages=[], status="archive_no_supported_entries")
        try:
            with ZipFile(BytesIO(body)) as archive:
                entry_names = [name for name in archive.namelist() if not name.endswith("/")]
                selected = self._select_archive_entries(entry_names)
                if not selected:
                    return ExtractionAttempt(
                        pages=[],
                        status="archive_no_supported_entries",
                        error_summary="archive readable but no supported entries",
                        metadata_json={"archive_entry_summaries": []},
                    )
                pages, issues = self._extract_archive_selected_entries(
                    selected,
                    read_entry=lambda name: archive.read(name),
                    method_prefix=ZIP_ARCHIVE_TEXT_EXTRACTION_METHOD,
                )
        except BadZipFile:
            return ExtractionAttempt(pages=[], status="archive_unreadable", error_summary="invalid zip archive")
        return self._archive_attempt_from_pages(selected, pages, issues)

    def _extract_external_archive_pages(self, file_name: str | None, body: bytes | None, *, extraction_kind: str) -> ExtractionAttempt:
        if not body:
            return ExtractionAttempt(pages=[], status="archive_no_supported_entries")
        if shutil.which("bsdtar") is None:
            return ExtractionAttempt(pages=[], status="archive_tool_unavailable", error_summary=f"bsdtar unavailable for {extraction_kind}")

        suffix = f".{extraction_kind}"
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as handle:
                handle.write(body)
                temp_path = handle.name
            listed = subprocess.run(
                ["bsdtar", "-tf", temp_path],
                capture_output=True,
                text=True,
                check=False,
            )
            if listed.returncode != 0:
                stderr = (listed.stderr or listed.stdout or "").strip()
                return ExtractionAttempt(pages=[], status="archive_unreadable", error_summary=stderr or f"{extraction_kind} archive unreadable")
            entry_names = [line.strip() for line in listed.stdout.splitlines() if line.strip() and not line.endswith("/")]
            selected = self._select_archive_entries(entry_names)
            if not selected:
                return ExtractionAttempt(
                    pages=[],
                    status="archive_no_supported_entries",
                    error_summary="archive readable but no supported entries",
                    metadata_json={"archive_entry_summaries": []},
                )
            pages, issues = self._extract_archive_selected_entries(
                selected,
                read_entry=lambda name: self._extract_external_archive_entry(temp_path, name),
                method_prefix=RAR_ARCHIVE_TEXT_EXTRACTION_METHOD if extraction_kind == "rar" else SEVEN_Z_ARCHIVE_TEXT_EXTRACTION_METHOD,
            )
            return self._archive_attempt_from_pages(selected, pages, issues)
        finally:
            if temp_path:
                try:
                    os.unlink(temp_path)
                except FileNotFoundError:
                    pass

    def _extract_external_archive_entry(self, archive_path: str, entry_name: str) -> bytes:
        result = subprocess.run(
            ["bsdtar", "-xOf", archive_path, entry_name],
            capture_output=True,
            check=False,
        )
        if result.returncode != 0:
            stderr = result.stderr.decode("utf-8", errors="ignore").strip()
            raise RuntimeError(stderr or f"unable to extract archive entry {entry_name}")
        return result.stdout

    def _select_archive_entries(self, entry_names: list[str]) -> list[SelectedArchiveEntry]:
        candidates = [
            name
            for name in entry_names
            if PurePosixPath(name).suffix.lower() in ARCHIVE_TEXT_EXTENSIONS and not PurePosixPath(name).name.startswith(".")
        ]
        candidates.sort(key=_archive_entry_priority)
        selected: list[SelectedArchiveEntry] = []
        for rank, name in enumerate(candidates[:ARCHIVE_ENTRY_LIMIT], start=1):
            targeting = classify_document_targeting(document_type="archive_entry", file_name=PurePosixPath(name).name, entry_name=name)
            selected.append(
                SelectedArchiveEntry(
                    entry_name=name,
                    entry_ext=PurePosixPath(name).suffix.lower(),
                    entry_rank=rank,
                    targeting_bucket=targeting.targeting_label,
                    targeting_reasons=targeting.targeting_reasons,
                    resolution_classification=targeting.resolution_classification,
                    resolution_reason=targeting.resolution_reason,
                )
            )
        return selected

    def _extract_archive_selected_entries(self, entry_names: list[SelectedArchiveEntry], *, read_entry, method_prefix: str) -> tuple[list[ExtractedPageText], list[dict]]:
        pages: list[ExtractedPageText] = []
        issues: list[dict] = []
        current_page_number = 1
        for entry in entry_names:
            entry_name = entry.entry_name
            try:
                body = read_entry(entry_name)
            except Exception as exc:
                issues.append({"entry_name": entry_name, "detail": str(exc)})
                continue
            if len(body) > ARCHIVE_ENTRY_MAX_BYTES:
                issues.append({"entry_name": entry_name, "detail": "entry too large"})
                continue
            extracted = self._extract_embedded_entry_pages(entry_name, body, method_prefix=method_prefix)
            if not extracted:
                issues.append({"entry_name": entry_name, "detail": "unsupported or no text"})
                continue
            for page in extracted:
                pages.append(
                    ExtractedPageText(
                        page_number=current_page_number,
                        text_content=f"[archive entry: {entry_name}]\n{page.text_content}",
                        extraction_method=f"{method_prefix}::{page.extraction_method}",
                        metadata_json={
                            **(page.metadata_json or {}),
                            "archive_entry_name": entry.entry_name,
                            "archive_entry_ext": entry.entry_ext,
                            "archive_entry_rank": entry.entry_rank,
                            "targeting_bucket": entry.targeting_bucket,
                            "targeting_reasons": entry.targeting_reasons,
                            "resolution_classification": entry.resolution_classification,
                            "resolution_reason": entry.resolution_reason,
                        },
                    )
                )
                current_page_number += 1
        return pages, issues

    def _extract_embedded_entry_pages(self, entry_name: str, body: bytes, *, method_prefix: str) -> list[ExtractedPageText]:
        extraction_kind = extraction_kind_for_name(entry_name)
        if extraction_kind is None:
            return []
        proxy = Document(
            tender_id=None,
            document_type="archive_entry",
            file_name=PurePosixPath(entry_name).name,
            title=PurePosixPath(entry_name).name,
            source_url="archive://embedded",
            storage_path=f"archive/{entry_name}",
            sha256="0" * 64,
            mime_type=None,
            content_bytes=body,
        )
        if extraction_kind in {"zip", "rar", "7z"}:
            return []
        attempt = self._extract_pages(proxy, extraction_kind)
        return attempt.pages

    def _archive_attempt_from_pages(
        self,
        selected_entries: list[SelectedArchiveEntry],
        pages: list[ExtractedPageText],
        issues: list[dict],
    ) -> ExtractionAttempt:
        issue_by_entry = {issue["entry_name"]: issue["detail"] for issue in issues}
        summaries = [
            {
                "entry_name": entry.entry_name,
                "entry_ext": entry.entry_ext,
                "targeting_bucket": entry.targeting_bucket,
                "targeting_reasons": entry.targeting_reasons,
                "resolution_classification": entry.resolution_classification,
                "resolution_reason": entry.resolution_reason,
                "entry_rank": entry.entry_rank,
                "status": "issue" if entry.entry_name in issue_by_entry else "readable",
                "detail": issue_by_entry.get(entry.entry_name),
            }
            for entry in selected_entries
        ]
        metadata_json = {
            "archive_entry_summaries": summaries,
            "archive_prioritized_entry_name": summaries[0]["entry_name"] if summaries else None,
            "archive_prioritized_entry_bucket": summaries[0]["targeting_bucket"] if summaries else None,
            "archive_prioritized_entry_resolution_classification": summaries[0]["resolution_classification"] if summaries else None,
        }
        if pages and issues:
            return ExtractionAttempt(
                pages=pages,
                status="completed_partial",
                error_summary=f"archive partial: {len(pages)} pages extracted; {len(issues)} entry issues",
                metadata_json=metadata_json,
            )
        if pages:
            return ExtractionAttempt(pages=pages, status="completed", metadata_json=metadata_json)
        if issues:
            return ExtractionAttempt(
                pages=[],
                status="archive_entries_unreadable",
                error_summary="; ".join(f"{issue['entry_name']}: {issue['detail']}" for issue in issues[:4]),
                metadata_json=metadata_json,
            )
        return ExtractionAttempt(pages=[], status="archive_no_supported_entries", metadata_json=metadata_json)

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
                "metadata_json": page.metadata_json or {},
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
                        metadata_json=row["metadata_json"],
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
                "metadata_json": statement.excluded.metadata_json,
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
