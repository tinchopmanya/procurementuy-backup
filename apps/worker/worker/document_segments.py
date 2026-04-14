from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
import re

from sqlalchemy import delete, select

from procurement_db.models import Document, DocumentPageText, DocumentSegment, IngestionRun, SourceSystem


DOCUMENT_SEGMENT_SOURCE_CODE = "document_segment_extraction"
DOCUMENT_SEGMENT_SOURCE_NAME = "Document segment extraction"
HEADING_PREFIXES = (
    "seccion",
    "section",
    "capitulo",
    "capítulo",
    "clausula",
    "cláusula",
    "anexo",
    "objeto",
    "definiciones",
    "condiciones",
    "especificaciones",
    "plazo",
    "garantia",
    "garantía",
    "precio",
    "forma de pago",
    "adjudicacion",
    "adjudicación",
    "proveedor",
    "organismo",
)


@dataclass(slots=True)
class DocumentSegmentExtractionResult:
    ingestion_run_id: str
    documents_seen: int
    documents_segmented: int
    segments_written: int


@dataclass(slots=True)
class ExtractedSegment:
    page_from: int
    page_to: int
    segment_order: int
    segment_type: str
    section_label: str | None
    text_content: str
    metadata_json: dict


class ExtractDocumentSegmentService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager

    def run(self, limit: int | None = None) -> DocumentSegmentExtractionResult:
        with self._session_manager.session() as session:
            source_system = self._ensure_source_system(session)
            run = IngestionRun(
                source_system_id=source_system.id,
                status="running",
                started_at=datetime.now(UTC),
                metadata_json={"source_code": source_system.code, "target": "document_segments"},
            )
            session.add(run)
            session.commit()

            try:
                documents = session.scalars(
                    select(Document)
                    .where(Document.text_extraction_status.in_(("completed", "completed_partial")))
                    .order_by(Document.text_extracted_at.desc().nullslast(), Document.created_at.desc())
                ).all()
                if limit is not None:
                    documents = documents[:limit]

                documents_segmented = 0
                segments_written = 0
                for document in documents:
                    pages = session.scalars(
                        select(DocumentPageText)
                        .where(DocumentPageText.document_id == document.id)
                        .order_by(DocumentPageText.page_number.asc())
                    ).all()
                    if not pages:
                        continue

                    segments = self._extract_segments(document, pages)
                    with session.begin_nested():
                        session.execute(delete(DocumentSegment).where(DocumentSegment.document_id == document.id))
                        session.add_all(
                            [
                                DocumentSegment(
                                    document_id=document.id,
                                    page_from=segment.page_from,
                                    page_to=segment.page_to,
                                    segment_order=segment.segment_order,
                                    segment_type=segment.segment_type,
                                    section_label=segment.section_label,
                                    text_content=segment.text_content,
                                    metadata_json=segment.metadata_json,
                                )
                                for segment in segments
                            ]
                        )
                    documents_segmented += 1
                    segments_written += len(segments)

                run.status = "completed"
                run.finished_at = datetime.now(UTC)
                run.records_seen = len(documents)
                run.records_written = segments_written
                run.metadata_json = {
                    **(run.metadata_json or {}),
                    "documents_segmented": documents_segmented,
                }
                session.commit()
            except Exception as exc:
                run.status = "failed"
                run.finished_at = datetime.now(UTC)
                run.error_summary = str(exc)
                session.commit()
                raise

        return DocumentSegmentExtractionResult(
            ingestion_run_id=str(run.id),
            documents_seen=run.records_seen,
            documents_segmented=(run.metadata_json or {}).get("documents_segmented", 0),
            segments_written=run.records_written,
        )

    def _extract_segments(self, document: Document, pages: list[DocumentPageText]) -> list[ExtractedSegment]:
        extracted: list[ExtractedSegment] = []
        segment_order = 0
        document_metadata = document.metadata_json or {}
        for page in pages:
            page_text = self._normalize_text(page.text_content)
            if not page_text:
                continue
            section_label = self._extract_section_label(page_text, page.metadata_json or {}, document_metadata)
            if section_label:
                extracted.append(
                    ExtractedSegment(
                        page_from=page.page_number,
                        page_to=page.page_number,
                        segment_order=segment_order,
                        segment_type="section_heading",
                        section_label=section_label,
                        text_content=section_label,
                        metadata_json={
                            "page_number": page.page_number,
                            "source": "heading_detection",
                            "extraction_method": page.extraction_method,
                        },
                    )
                )
                segment_order += 1

            paragraphs = self._split_page_segments(page_text)
            for paragraph in paragraphs[:8]:
                extracted.append(
                    ExtractedSegment(
                        page_from=page.page_number,
                        page_to=page.page_number,
                        segment_order=segment_order,
                        segment_type="page_segment",
                        section_label=section_label,
                        text_content=paragraph,
                        metadata_json={
                            "page_number": page.page_number,
                            "char_length": len(paragraph),
                            "token_count": len(paragraph.split()),
                            "extraction_method": page.extraction_method,
                        },
                    )
                )
                segment_order += 1

            page_excerpt = self._compact_text(page_text, limit=260)
            if page_excerpt:
                extracted.append(
                    ExtractedSegment(
                        page_from=page.page_number,
                        page_to=page.page_number,
                        segment_order=segment_order,
                        segment_type="page_excerpt",
                        section_label=section_label,
                        text_content=page_excerpt,
                        metadata_json={
                            "page_number": page.page_number,
                            "char_length": len(page_excerpt),
                            "source": "page_excerpt",
                            "extraction_method": page.extraction_method,
                        },
                    )
                )
                segment_order += 1
        return extracted

    def _extract_section_label(self, page_text: str, page_metadata: dict, document_metadata: dict) -> str | None:
        for source in (page_metadata or {}, document_metadata or {}):
            for key in ("section_label", "source_label", "source_title", "archive_prioritized_entry_name"):
                value = self._normalize_text(source.get(key))
                if value:
                    return value[:120]

        lines = [self._normalize_text(line) for line in re.split(r"[\r\n]+", page_text) if self._normalize_text(line)]
        for line in lines[:8]:
            normalized = self._normalize_for_search(line)
            if any(normalized.startswith(prefix) for prefix in HEADING_PREFIXES):
                return line[:120]
            if len(line.split()) <= 10 and line.isupper():
                return line[:120]
        return None

    def _split_page_segments(self, page_text: str) -> list[str]:
        normalized_text = page_text.replace("\r", "\n")
        paragraph_chunks = [
            self._normalize_text(chunk)
            for chunk in re.split(r"\n\s*\n|(?<=[\.\:\;])\s{2,}", normalized_text)
            if self._normalize_text(chunk)
        ]
        if paragraph_chunks:
            return [self._compact_text(chunk, limit=220) for chunk in paragraph_chunks]
        sentence_chunks = [
            self._normalize_text(chunk)
            for chunk in re.split(r"(?<=[\.\!\?])\s+", normalized_text)
            if self._normalize_text(chunk)
        ]
        if sentence_chunks:
            return [self._compact_text(chunk, limit=220) for chunk in sentence_chunks]
        return [self._compact_text(normalized_text, limit=220)]

    def _compact_text(self, text: str, limit: int) -> str:
        compact = self._normalize_text(text)
        if len(compact) <= limit:
            return compact
        return compact[: limit - 3].rstrip() + "..."

    def _normalize_text(self, text: str | None) -> str:
        if not text:
            return ""
        return " ".join(str(text).split()).strip()

    def _normalize_for_search(self, text: str | None) -> str:
        return re.sub(r"[^a-z0-9áéíóúñü]+", " ", self._normalize_text(text).lower())

    def _ensure_source_system(self, session) -> SourceSystem:
        source_system = session.scalar(select(SourceSystem).where(SourceSystem.code == DOCUMENT_SEGMENT_SOURCE_CODE))
        if source_system is None:
            source_system = SourceSystem(
                code=DOCUMENT_SEGMENT_SOURCE_CODE,
                name=DOCUMENT_SEGMENT_SOURCE_NAME,
                base_url="postgresql://document_segments",
                active=True,
            )
            session.add(source_system)
            session.flush()
        return source_system
