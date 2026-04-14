from __future__ import annotations

from contextlib import contextmanager
from datetime import UTC, datetime
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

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
from procurement_db.models import Document, DocumentPageText, DocumentSegment, IngestionRun, Tender
from worker.document_text import ExtractDocumentTextService, PypdfNativeTextExtractor, _archive_entry_priority
from worker.document_segments import ExtractDocumentSegmentService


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


def build_zip_xml_document(entries: dict[str, str]) -> bytes:
    buffer = BytesIO()
    with ZipFile(buffer, "w", compression=ZIP_DEFLATED) as archive:
        for name, content in entries.items():
            archive.writestr(name, content)
    return buffer.getvalue()


def build_zip_archive(entries: dict[str, bytes]) -> bytes:
    buffer = BytesIO()
    with ZipFile(buffer, "w", compression=ZIP_DEFLATED) as archive:
        for name, content in entries.items():
            archive.writestr(name, content)
    return buffer.getvalue()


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


def seed_documents(session_manager: StubSessionManager) -> tuple[Document, Document, Document, Document]:
    pdf_bytes = build_pdf_with_text(["Hola PDF", "Segunda pagina"])
    html_bytes = b"<html><body><h1>Proveedor adjudicatario</h1><p>ACME SA RUT 216684990015</p></body></html>"
    docx_bytes = build_zip_xml_document(
        {
            "[Content_Types].xml": "<Types></Types>",
            "word/document.xml": "<document><body><p><t>Razon social del proveedor: ACME SA</t></p><p><t>RUT proveedor: 216684990015</t></p></body></document>",
        }
    )
    xlsx_bytes = build_zip_xml_document(
        {
            "[Content_Types].xml": "<Types></Types>",
            "xl/sharedStrings.xml": "<sst><si><t>Proveedor adjudicatario</t></si><si><t>ACME SA</t></si><si><t>216684990015</t></si></sst>",
            "xl/worksheets/sheet1.xml": "<worksheet><sheetData><row><c t='s'><v>0</v></c><c t='s'><v>1</v></c><c t='s'><v>2</v></c></row></sheetData></worksheet>",
        }
    )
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
        html_document = Document(
            tender=tender,
            document_type="anexo",
            file_name="ficha.html",
            title="Ficha HTML",
            source_url="https://example.test/ficha.html",
            storage_path="docs/ficha.html",
            sha256="b" * 64,
            mime_type="text/html",
            downloaded_at=datetime(2026, 4, 8, 0, 31, tzinfo=UTC),
            content_bytes=html_bytes,
        )
        docx_document = Document(
            tender=tender,
            document_type="anexo",
            file_name="formulario.docx",
            title="Formulario DOCX",
            source_url="https://example.test/formulario.docx",
            storage_path="docs/formulario.docx",
            sha256="c" * 64,
            mime_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            downloaded_at=datetime(2026, 4, 8, 0, 32, tzinfo=UTC),
            content_bytes=docx_bytes,
        )
        xlsx_document = Document(
            tender=tender,
            document_type="anexo",
            file_name="rubrado.xlsx",
            title="Rubrado XLSX",
            source_url="https://example.test/rubrado.xlsx",
            storage_path="docs/rubrado.xlsx",
            sha256="d" * 64,
            mime_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            downloaded_at=datetime(2026, 4, 8, 0, 33, tzinfo=UTC),
            content_bytes=xlsx_bytes,
        )
        session.add_all([tender, pdf_document, html_document, docx_document, xlsx_document])
        session.commit()
        session.refresh(pdf_document)
        session.refresh(html_document)
        session.refresh(docx_document)
        session.refresh(xlsx_document)
        return pdf_document, html_document, docx_document, xlsx_document


def seed_legacy_and_archive_documents(session_manager: StubSessionManager) -> tuple[Document, Document, Document]:
    doc_bytes = (
        b"\xd0\xcf\x11\xe0Legacy DOC\x00Proveedor adjudicatario: ACME SA\x00RUT proveedor: 216684990015\x00"
    )
    xls_bytes = (
        b"\xd0\xcf\x11\xe0Legacy XLS\x00Empresa adjudicataria\x00ACME SA\x00216684990015\x00Monto UYU 1000\x00"
    )
    zip_bytes = build_zip_archive(
        {
            "oferta/proveedor.txt": b"Proveedor adjudicatario: ACME SA\nRUT proveedor: 216684990015\n",
            "tablas/rubrado.xlsx": build_zip_xml_document(
                {
                    "[Content_Types].xml": "<Types></Types>",
                    "xl/sharedStrings.xml": "<sst><si><t>Empresa adjudicataria</t></si><si><t>ACME SA</t></si><si><t>216684990015</t></si></sst>",
                    "xl/worksheets/sheet1.xml": "<worksheet><sheetData><row><c t='s'><v>0</v></c><c t='s'><v>1</v></c><c t='s'><v>2</v></c></row></sheetData></worksheet>",
                }
            ),
        }
    )
    with session_manager.session() as session:
        tender = Tender(external_id="arce-current-calls:legacy", title="Tender Legacy", status="active")
        doc_document = Document(
            tender=tender,
            document_type="anexo",
            file_name="formulario.doc",
            title="Formulario DOC",
            source_url="https://example.test/formulario.doc",
            storage_path="docs/formulario.doc",
            sha256="e" * 64,
            mime_type="application/msword",
            downloaded_at=datetime(2026, 4, 8, 0, 34, tzinfo=UTC),
            content_bytes=doc_bytes,
        )
        xls_document = Document(
            tender=tender,
            document_type="anexo",
            file_name="rubrado.xls",
            title="Rubrado XLS",
            source_url="https://example.test/rubrado.xls",
            storage_path="docs/rubrado.xls",
            sha256="f" * 64,
            mime_type="application/vnd.ms-excel",
            downloaded_at=datetime(2026, 4, 8, 0, 35, tzinfo=UTC),
            content_bytes=xls_bytes,
        )
        zip_document = Document(
            tender=tender,
            document_type="anexo",
            file_name="ofertas.zip",
            title="Ofertas ZIP",
            source_url="https://example.test/ofertas.zip",
            storage_path="docs/ofertas.zip",
            sha256="g" * 64,
            mime_type="application/zip",
            downloaded_at=datetime(2026, 4, 8, 0, 36, tzinfo=UTC),
            content_bytes=zip_bytes,
        )
        session.add_all([tender, doc_document, xls_document, zip_document])
        session.commit()
        session.refresh(doc_document)
        session.refresh(xls_document)
        session.refresh(zip_document)
        return doc_document, xls_document, zip_document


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
    pdf_document, html_document, docx_document, xlsx_document = seed_documents(session_manager)
    service = ExtractDocumentTextService(session_manager=session_manager)

    result = service.run(limit=10)

    assert result.documents_seen == 4
    assert result.documents_extracted == 4
    assert result.pages_written == 5

    with session_manager.session() as session:
        refreshed_pdf = session.get(Document, pdf_document.id)
        refreshed_html = session.get(Document, html_document.id)
        refreshed_docx = session.get(Document, docx_document.id)
        refreshed_xlsx = session.get(Document, xlsx_document.id)
        pdf_pages = session.scalars(
            select(DocumentPageText).where(DocumentPageText.document_id == pdf_document.id).order_by(DocumentPageText.page_number)
        ).all()
        html_pages = session.scalars(select(DocumentPageText).where(DocumentPageText.document_id == html_document.id)).all()
        docx_pages = session.scalars(select(DocumentPageText).where(DocumentPageText.document_id == docx_document.id)).all()
        xlsx_pages = session.scalars(select(DocumentPageText).where(DocumentPageText.document_id == xlsx_document.id)).all()
        run = session.scalar(select(IngestionRun).where(IngestionRun.records_written == 5))

    assert refreshed_pdf is not None
    assert refreshed_pdf.text_extraction_status == "completed"
    assert refreshed_pdf.text_extracted_at is not None
    assert refreshed_html is not None
    assert refreshed_html.text_extraction_status == "completed"
    assert refreshed_docx is not None
    assert refreshed_docx.text_extraction_status == "completed"
    assert refreshed_xlsx is not None
    assert refreshed_xlsx.text_extraction_status == "completed"
    assert len(pdf_pages) == 2
    assert pdf_pages[0].extraction_method == "pdf_native_pypdf"
    assert "Hola PDF" in pdf_pages[0].text_content
    assert len(html_pages) == 1
    assert html_pages[0].extraction_method == "html_text_basic"
    assert "ACME SA RUT 216684990015" in html_pages[0].text_content
    assert len(docx_pages) == 1
    assert docx_pages[0].extraction_method == "docx_xml_basic"
    assert "RUT proveedor: 216684990015" in docx_pages[0].text_content
    assert len(xlsx_pages) == 1
    assert xlsx_pages[0].extraction_method == "xlsx_xml_basic"
    assert "Proveedor adjudicatario" in xlsx_pages[0].text_content
    assert run is not None
    assert run.status == "completed"


def test_extract_document_text_service_is_idempotent_on_rerun() -> None:
    session_manager = build_session_manager()
    pdf_document, html_document, docx_document, xlsx_document = seed_documents(session_manager)
    service = ExtractDocumentTextService(session_manager=session_manager)

    first = service.run(limit=10)
    second = service.run(limit=10)

    assert first.documents_extracted == 4
    assert second.documents_extracted == 4
    assert second.pages_written == 5

    with session_manager.session() as session:
        pages = session.scalars(
            select(DocumentPageText).order_by(DocumentPageText.document_id, DocumentPageText.page_number)
        ).all()

    assert len(pages) == 5
    assert {page.document_id for page in pages} == {pdf_document.id, html_document.id, docx_document.id, xlsx_document.id}


def test_extract_document_text_service_reads_legacy_doc_xls_and_zip_archives() -> None:
    session_manager = build_session_manager()
    doc_document, xls_document, zip_document = seed_legacy_and_archive_documents(session_manager)
    service = ExtractDocumentTextService(session_manager=session_manager)

    result = service.run(limit=10)

    assert result.documents_seen == 3
    assert result.documents_extracted == 3

    with session_manager.session() as session:
        refreshed_doc = session.get(Document, doc_document.id)
        refreshed_xls = session.get(Document, xls_document.id)
        refreshed_zip = session.get(Document, zip_document.id)
        doc_pages = session.scalars(select(DocumentPageText).where(DocumentPageText.document_id == doc_document.id)).all()
        xls_pages = session.scalars(select(DocumentPageText).where(DocumentPageText.document_id == xls_document.id)).all()
        zip_pages = session.scalars(
            select(DocumentPageText).where(DocumentPageText.document_id == zip_document.id).order_by(DocumentPageText.page_number)
        ).all()

    assert refreshed_doc is not None
    assert refreshed_doc.text_extraction_status == "completed"
    assert doc_pages[0].extraction_method == "doc_binary_strings_basic"
    assert "216684990015" in doc_pages[0].text_content
    assert refreshed_xls is not None
    assert refreshed_xls.text_extraction_status == "completed"
    assert xls_pages[0].extraction_method == "xls_binary_strings_basic"
    assert "Empresa adjudicataria" in xls_pages[0].text_content
    assert refreshed_zip is not None
    assert refreshed_zip.text_extraction_status == "completed"
    assert refreshed_zip.metadata_json["archive_prioritized_entry_name"] == "oferta/proveedor.txt"
    assert refreshed_zip.metadata_json["archive_entry_summaries"][0]["entry_rank"] == 1
    assert refreshed_zip.metadata_json["archive_entry_summaries"][0]["resolution_classification"] is None
    assert len(zip_pages) >= 2
    assert zip_pages[0].extraction_method.startswith("zip_archive_embedded::")
    assert "[archive entry:" in zip_pages[0].text_content
    assert zip_pages[0].metadata_json["archive_entry_name"] == "oferta/proveedor.txt"
    assert zip_pages[0].metadata_json["targeting_bucket"] == "supplier_evidence_candidate"
    assert zip_pages[0].metadata_json["resolution_classification"] is None
    assert any("Proveedor adjudicatario" in page.text_content for page in zip_pages)


def test_archive_entry_priority_prefers_adjudication_like_entries() -> None:
    entries = [
        "formularios/pliego_general.pdf",
        "resolucion_adjudicacion/acme_sa_rut.pdf",
        "constancias/garantia.txt",
        "tablas/cuadro_comparativo.xlsx",
    ]

    ordered = sorted(entries, key=_archive_entry_priority)

    assert ordered[0] == "resolucion_adjudicacion/acme_sa_rut.pdf"
    assert ordered[1] == "tablas/cuadro_comparativo.xlsx"
    assert ordered[-1] == "formularios/pliego_general.pdf"


def test_extract_document_text_service_prioritizes_metadata_rich_documents_before_newer_baseline() -> None:
    session_manager = build_session_manager()
    with session_manager.session() as session:
        tender = Tender(external_id="arce-current-calls:priority", title="Tender prioridad", status="active")
        baseline = Document(
            tender=tender,
            document_type="pliego",
            file_name="pliego_generico.html",
            title="Pliego generico",
            source_url="https://example.test/pliego_generico.html",
            storage_path="docs/pliego_generico.html",
            sha256="h" * 64,
            mime_type="text/html",
            downloaded_at=datetime(2026, 4, 8, 2, 0, tzinfo=UTC),
            content_bytes=b"<html><body>Pliego base general</body></html>",
        )
        targeted = Document(
            tender=tender,
            document_type="anexo",
            file_name="adjunto_1.html",
            title="Adjunto generico",
            metadata_json={
                "source_title": "Resolucion de adjudicacion ACME",
                "source_label": "Resolucion de adjudicacion ACME",
                "source_link_text": "Resolucion de adjudicacion ACME",
                "source_link_context": "xml:aclaraciones_adj/aclaracion/@texto",
            },
            source_url="https://example.test/adjunto_1.html",
            storage_path="docs/adjunto_1.html",
            sha256="i" * 64,
            mime_type="text/html",
            downloaded_at=datetime(2026, 4, 8, 1, 0, tzinfo=UTC),
            content_bytes=b"<html><body>Proveedor adjudicatario ACME SA RUT 216684990015</body></html>",
        )
        admin_like = Document(
            tender=tender,
            document_type="aclaracion_llamado",
            file_name="resolucion_prorroga.html",
            title="Resolucion de prorroga",
            metadata_json={
                "source_title": "Resolucion de prorroga",
                "source_label": "Resolucion de prorroga",
                "source_link_text": "Resolucion de prorroga",
                "source_link_context": "xml:aclaraciones_adj/aclaracion/@texto",
            },
            source_url="https://example.test/resolucion_prorroga.html",
            storage_path="docs/resolucion_prorroga.html",
            sha256="j" * 64,
            mime_type="text/html",
            downloaded_at=datetime(2026, 4, 8, 3, 0, tzinfo=UTC),
            content_bytes=b"<html><body>Resolucion de prorroga del llamado</body></html>",
        )
        session.add_all([tender, baseline, targeted, admin_like])
        session.commit()
        session.refresh(baseline)
        session.refresh(targeted)
        session.refresh(admin_like)

    service = ExtractDocumentTextService(session_manager=session_manager)
    result = service.run(limit=1)

    assert result.documents_seen == 1
    assert result.documents_extracted == 1

    with session_manager.session() as session:
        refreshed_baseline = session.get(Document, baseline.id)
        refreshed_targeted = session.get(Document, targeted.id)
        refreshed_admin_like = session.get(Document, admin_like.id)
        targeted_pages = session.scalars(select(DocumentPageText).where(DocumentPageText.document_id == targeted.id)).all()
        baseline_pages = session.scalars(select(DocumentPageText).where(DocumentPageText.document_id == baseline.id)).all()
        admin_like_pages = session.scalars(select(DocumentPageText).where(DocumentPageText.document_id == admin_like.id)).all()

    assert refreshed_targeted is not None
    assert refreshed_targeted.text_extraction_status == "completed"
    assert len(targeted_pages) == 1
    assert refreshed_admin_like is not None
    assert refreshed_admin_like.text_extraction_status == "pending"
    assert admin_like_pages == []
    assert refreshed_baseline is not None
    assert refreshed_baseline.text_extraction_status == "pending"
    assert baseline_pages == []


def test_get_document_text_endpoint_returns_pages() -> None:
    session_manager = build_session_manager()
    pdf_document, _, _, _ = seed_documents(session_manager)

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
    assert payload["pages"][0]["metadata_json"] == {}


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
    pdf_document, _, _, _ = seed_documents(session_manager)

    app = create_app()
    app.dependency_overrides[document_dependencies.get_document_query_service] = lambda: DocumentQueryService(session_manager)
    client = TestClient(app)

    metadata_response = client.get(f"/api/v1/documents/{pdf_document.id}")
    assert metadata_response.status_code == 200
    metadata_payload = metadata_response.json()
    assert metadata_payload["download_url"] == f"/api/v1/documents/{pdf_document.id}/download"
    assert metadata_payload["file_extension"] == "pdf"
    assert metadata_payload["file_size_bytes"] > 0
    assert metadata_payload["metadata_json"] == {}

    download_response = client.get(metadata_payload["download_url"])
    assert download_response.status_code == 200
    assert download_response.headers["content-type"].startswith("application/pdf")
    assert "inline;" in download_response.headers["content-disposition"]


def test_extract_document_segment_service_persists_segments_and_sections() -> None:
    session_manager = build_session_manager()
    pdf_document, html_document, docx_document, xlsx_document = seed_documents(session_manager)
    ExtractDocumentTextService(session_manager=session_manager).run(limit=10)

    result = ExtractDocumentSegmentService(session_manager=session_manager).run(limit=10)

    assert result.documents_seen == 4
    assert result.documents_segmented == 4
    assert result.segments_written > 0

    with session_manager.session() as session:
        pdf_segments = session.scalars(
            select(DocumentSegment)
            .where(DocumentSegment.document_id == pdf_document.id)
            .order_by(DocumentSegment.segment_order.asc())
        ).all()
        html_segments = session.scalars(
            select(DocumentSegment)
            .where(DocumentSegment.document_id == html_document.id)
            .order_by(DocumentSegment.segment_order.asc())
        ).all()
        run = session.scalar(select(IngestionRun).where(IngestionRun.records_written == result.segments_written))

    assert pdf_segments
    assert any(segment.segment_type == "page_segment" for segment in pdf_segments)
    assert any(segment.segment_type == "page_excerpt" for segment in pdf_segments)
    assert html_segments
    assert run is not None
    assert run.metadata_json["documents_segmented"] == 4


def test_extract_document_segment_service_is_idempotent_on_rerun() -> None:
    session_manager = build_session_manager()
    pdf_document, _, _, _ = seed_documents(session_manager)
    ExtractDocumentTextService(session_manager=session_manager).run(limit=10)
    service = ExtractDocumentSegmentService(session_manager=session_manager)

    first = service.run(limit=10)
    second = service.run(limit=10)

    assert first.documents_segmented == 4
    assert second.documents_segmented == 4

    with session_manager.session() as session:
        pdf_segments = session.scalars(
            select(DocumentSegment)
            .where(DocumentSegment.document_id == pdf_document.id)
            .order_by(DocumentSegment.segment_order.asc())
        ).all()

    assert pdf_segments
    assert len(pdf_segments) == len({(segment.document_id, segment.segment_order, segment.segment_type) for segment in pdf_segments})
