from __future__ import annotations

from contextlib import contextmanager
from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.dependencies import document as document_dependencies
from app.dependencies import document_text as document_text_dependencies
from app.main import create_app
from app.services.document import DocumentQueryService
from app.services.document_text import DocumentTextQueryService
from procurement_db.base import Base
from procurement_db.models import Document, DocumentPageText, IngestionRun, Tender
from worker.document_text import ExtractDocumentTextService, PypdfNativeTextExtractor


def build_pdf_with_text(page_texts: list[str]) -> bytes:
    def escape_pdf_text(value: str) -> str:
        return value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    objects: list[tuple[int, bytes]] = []
    font_object_id = 3
    first_page_object_id = 4
    page_object_ids = [first_page_object_id + index * 2 for index in range(len(page_texts))]
    content_object_ids = [object_id + 1 for object_id in page_object_ids]

    kids = " ".join(f"{object_id} 0 R" for object_id in page_object_ids)
    objects.append((1, b"<< /Type /Catalog /Pages 2 0 R >>"))
    objects.append((2, f"<< /Type /Pages /Kids [{kids}] /Count {len(page_object_ids)} >>".encode("ascii")))
    objects.append((font_object_id, b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"))

    for page_object_id, content_object_id, page_text in zip(page_object_ids, content_object_ids, page_texts, strict=True):
        content_stream = f"BT /F1 12 Tf 72 720 Td ({escape_pdf_text(page_text)}) Tj ET".encode("latin-1")
        objects.append(
            (
                page_object_id,
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 {font_object_id} 0 R >> >> /Contents {content_object_id} 0 R >>".encode(
                    "ascii"
                ),
            )
        )
        objects.append(
            (
                content_object_id,
                b"<< /Length " + str(len(content_stream)).encode("ascii") + b" >>\nstream\n" + content_stream + b"\nendstream",
            )
        )

    pdf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: dict[int, int] = {}
    for object_id, payload in objects:
        offsets[object_id] = len(pdf)
        pdf.extend(f"{object_id} 0 obj\n".encode("ascii"))
        pdf.extend(payload)
        pdf.extend(b"\nendobj\n")

    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for object_id in range(1, len(objects) + 1):
        pdf.extend(f"{offsets[object_id]:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF".encode("ascii")
    )
    return bytes(pdf)


class StubSessionManager:
    def __init__(self, session_factory) -> None:
        self._session_factory = session_factory

    @contextmanager
    def session(self):
        session = self._session_factory()
        try:
            yield session
        finally:
            session.close()


def build_session_manager() -> StubSessionManager:
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    return StubSessionManager(session_factory)


def seed_documents(session_manager: StubSessionManager) -> tuple[Document, Document]:
    pdf_bytes = build_pdf_with_text(["Hola PDF", "Segunda pagina"])
    with session_manager.session() as session:
        tender = Tender(external_id="arce-current-calls:pdf", title="Tender PDF", status="active")
        pdf_document = Document(
            tender=tender,
            document_type="pliego",
            file_name="pliego.pdf",
            title="Pliego PDF",
            source_url="https://example.test/pliego.pdf",
            storage_path="docs/pliego.pdf",
            sha256="a" * 64,
            mime_type="application/pdf",
            downloaded_at=datetime(2026, 4, 8, 0, 30, tzinfo=UTC),
            content_bytes=pdf_bytes,
        )
        txt_document = Document(
            tender=tender,
            document_type="anexo",
            file_name="nota.txt",
            title="Nota",
            source_url="https://example.test/nota.txt",
            storage_path="docs/nota.txt",
            sha256="b" * 64,
            mime_type="text/plain",
            downloaded_at=datetime(2026, 4, 8, 0, 31, tzinfo=UTC),
            content_bytes=b"hola",
        )
        session.add_all([tender, pdf_document, txt_document])
        session.commit()
        session.refresh(pdf_document)
        session.refresh(txt_document)
        return pdf_document, txt_document


def test_pypdf_native_text_extractor_reads_pages() -> None:
    pdf_document = Document(
        tender_id=None,
        document_type="pliego",
        file_name="pliego.pdf",
        title="Pliego PDF",
        source_url="https://example.test/pliego.pdf",
        storage_path="docs/pliego.pdf",
        sha256="a" * 64,
        mime_type="application/pdf",
        content_bytes=build_pdf_with_text(["Texto uno", "Texto dos"]),
    )

    pages = PypdfNativeTextExtractor().extract_pages(pdf_document)

    assert len(pages) == 2
    assert pages[0].page_number == 1
    assert "Texto uno" in pages[0].text_content
    assert "Texto dos" in pages[1].text_content


def test_extract_document_text_service_persists_page_text_and_statuses() -> None:
    session_manager = build_session_manager()
    pdf_document, txt_document = seed_documents(session_manager)
    service = ExtractDocumentTextService(session_manager=session_manager)

    result = service.run(limit=10)

    assert result.documents_seen == 2
    assert result.documents_extracted == 1
    assert result.pages_written == 2

    with session_manager.session() as session:
        refreshed_pdf = session.get(Document, pdf_document.id)
        refreshed_txt = session.get(Document, txt_document.id)
        pages = session.scalars(
            select(DocumentPageText).where(DocumentPageText.document_id == pdf_document.id).order_by(DocumentPageText.page_number)
        ).all()
        run = session.scalar(select(IngestionRun).where(IngestionRun.records_written == 2))

    assert refreshed_pdf is not None
    assert refreshed_pdf.text_extraction_status == "completed"
    assert refreshed_pdf.text_extracted_at is not None
    assert refreshed_txt is not None
    assert refreshed_txt.text_extraction_status == "skipped_non_pdf"
    assert len(pages) == 2
    assert pages[0].extraction_method == "pdf_native_pypdf"
    assert "Hola PDF" in pages[0].text_content
    assert run is not None
    assert run.status == "completed"


def test_get_document_text_endpoint_returns_pages() -> None:
    session_manager = build_session_manager()
    pdf_document, _ = seed_documents(session_manager)

    with session_manager.session() as session:
        session.add_all(
            [
                DocumentPageText(
                    document_id=pdf_document.id,
                    page_number=1,
                    text_content="Texto pagina 1",
                    extraction_method="pdf_native_pypdf",
                ),
                DocumentPageText(
                    document_id=pdf_document.id,
                    page_number=2,
                    text_content="Texto pagina 2",
                    extraction_method="pdf_native_pypdf",
                ),
            ]
        )
        document = session.get(Document, pdf_document.id)
        document.text_extraction_status = "completed"
        document.text_extracted_at = datetime(2026, 4, 8, 0, 45, tzinfo=UTC)
        session.commit()

    app = create_app()
    app.dependency_overrides[document_text_dependencies.get_document_text_query_service] = lambda: DocumentTextQueryService(
        session_manager
    )
    client = TestClient(app)

    response = client.get(f"/api/v1/documents/{pdf_document.id}/text")

    assert response.status_code == 200
    payload = response.json()
    assert payload["document_id"] == str(pdf_document.id)
    assert payload["text_extraction_status"] == "completed"
    assert len(payload["pages"]) == 2
    assert payload["pages"][0]["page_number"] == 1


def test_get_document_text_endpoint_returns_404_for_missing_document() -> None:
    session_manager = build_session_manager()
    app = create_app()
    app.dependency_overrides[document_text_dependencies.get_document_text_query_service] = lambda: DocumentTextQueryService(
        session_manager
    )
    client = TestClient(app)

    response = client.get("/api/v1/documents/00000000-0000-0000-0000-000000000000/text")

    assert response.status_code == 404


def test_get_document_metadata_and_download_endpoints() -> None:
    session_manager = build_session_manager()
    pdf_document, _ = seed_documents(session_manager)

    app = create_app()
    app.dependency_overrides[document_dependencies.get_document_query_service] = lambda: DocumentQueryService(session_manager)
    client = TestClient(app)

    metadata_response = client.get(f"/api/v1/documents/{pdf_document.id}")
    assert metadata_response.status_code == 200
    metadata_payload = metadata_response.json()
    assert metadata_payload["download_url"] == f"/api/v1/documents/{pdf_document.id}/download"
    assert metadata_payload["file_extension"] == "pdf"
    assert metadata_payload["file_size_bytes"] > 0

    download_response = client.get(metadata_payload["download_url"])
    assert download_response.status_code == 200
    assert download_response.headers["content-type"].startswith("application/pdf")
    assert "inline;" in download_response.headers["content-disposition"]
    assert len(download_response.content) > 0
