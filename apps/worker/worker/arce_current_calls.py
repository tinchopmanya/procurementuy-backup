from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Protocol
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

from sqlalchemy import select

from procurement_db.models import IngestionRun, RawRecord, SourceSnapshot, SourceSystem, Tender


ARCE_SOURCE_CODE = "arce_current_calls"
ARCE_SOURCE_NAME = "ARCE current calls"
ARCE_REPORT_URL = "https://www.comprasestatales.gub.uy/comprasenlinea/jboss/generarReporte"


@dataclass(slots=True)
class FetchedSnapshot:
    request_url: str
    fetched_at: datetime
    content_type: str
    body: bytes


@dataclass(slots=True)
class ParsedTenderRecord:
    source_record_id: str
    external_id: str
    title: str
    summary: str | None
    published_at: datetime | None
    closing_at: datetime | None
    procurement_method: str | None
    raw_status_code: str | None
    raw_xml: str
    metadata: dict


@dataclass(slots=True)
class ParsedArceReport:
    generated_at: datetime | None
    reported_count: int | None
    records: list[ParsedTenderRecord]


@dataclass(slots=True)
class IngestionResult:
    ingestion_run_id: str
    source_snapshot_id: str
    records_seen: int
    records_written: int
    content_sha256: str


class SnapshotFetcher(Protocol):
    def fetch_report(self, start_date: date, end_date: date) -> FetchedSnapshot: ...


def parse_arce_datetime(value: str | None, fmt: str) -> datetime | None:
    if not value:
        return None
    return datetime.strptime(value.strip(), fmt).replace(tzinfo=UTC)


def build_arce_query_url(
    start_date: date,
    end_date: date,
    tipo_publicacion: str = "lv",
    tipo_compra: str = "",
    base_url: str = ARCE_REPORT_URL,
) -> str:
    params = {
        "tipo_publicacion": tipo_publicacion,
        "tipo_compra": tipo_compra,
        "dia_inicial": f"{start_date.day:02d}",
        "mes_inicial": f"{start_date.month:02d}",
        "anio_inicial": str(start_date.year),
        "hora_inicial": "0",
        "dia_final": f"{end_date.day:02d}",
        "mes_final": f"{end_date.month:02d}",
        "anio_final": str(end_date.year),
        "hora_final": "23",
    }
    return f"{base_url}?{urlencode(params)}"


class ArceCurrentCallsClient:
    def __init__(self, base_url: str = ARCE_REPORT_URL, user_agent: str = "procurementuy/0.1") -> None:
        self._base_url = base_url
        self._user_agent = user_agent

    def fetch_report(self, start_date: date, end_date: date) -> FetchedSnapshot:
        request_url = build_arce_query_url(start_date=start_date, end_date=end_date, base_url=self._base_url)
        request = Request(request_url, headers={"User-Agent": self._user_agent})
        with urlopen(request, timeout=60) as response:
            return FetchedSnapshot(
                request_url=request_url,
                fetched_at=datetime.now(UTC),
                content_type=response.headers.get_content_type(),
                body=response.read(),
            )


def parse_arce_current_calls(body: bytes) -> ParsedArceReport:
    root = ET.fromstring(body)
    header = root.find("reporte_cabezal")
    generated_at = parse_arce_datetime(header.attrib.get("fecha_generado") if header is not None else None, "%d/%m/%Y %H:%M")
    reported_count_raw = header.attrib.get("cant_compras") if header is not None else None
    reported_count = int(reported_count_raw) if reported_count_raw and reported_count_raw.isdigit() else None

    records: list[ParsedTenderRecord] = []
    for compra in root.findall("./reporte_dato/compra"):
        source_record_id = compra.attrib["id_compra"]
        num_compra = compra.attrib.get("num_compra")
        anio_compra = compra.attrib.get("anio_compra")
        procurement_method = compra.attrib.get("id_tipocompra")

        records.append(
            ParsedTenderRecord(
                source_record_id=source_record_id,
                external_id=f"arce-current-calls:{source_record_id}",
                title=compra.attrib.get("objeto", "").strip() or f"Compra {source_record_id}",
                summary=f"Llamado vigente ARCE {num_compra}/{anio_compra}" if num_compra and anio_compra else None,
                published_at=parse_arce_datetime(compra.attrib.get("fecha_publicacion"), "%d/%m/%Y %H:%M"),
                closing_at=parse_arce_datetime(compra.attrib.get("fecha_hora_tope_entrega"), "%d/%m/%Y %H:%M"),
                procurement_method=procurement_method,
                raw_status_code=compra.attrib.get("estado_compra"),
                raw_xml=ET.tostring(compra, encoding="unicode"),
                metadata={
                    "id_inciso": compra.attrib.get("id_inciso"),
                    "id_ue": compra.attrib.get("id_ue"),
                    "num_compra": num_compra,
                    "anio_compra": anio_compra,
                    "id_tipocompra": procurement_method,
                    "subtipo_compra": compra.attrib.get("subtipo_compra"),
                    "estado_compra": compra.attrib.get("estado_compra"),
                    "fecha_ult_mod_llamado": compra.attrib.get("fecha_ult_mod_llamado"),
                    "fecha_hora_apertura": compra.attrib.get("fecha_hora_apertura"),
                },
            )
        )

    return ParsedArceReport(generated_at=generated_at, reported_count=reported_count, records=records)


class IngestArceCurrentCallsService:
    def __init__(self, session_manager, snapshot_fetcher: SnapshotFetcher | None = None) -> None:
        self._session_manager = session_manager
        self._snapshot_fetcher = snapshot_fetcher or ArceCurrentCallsClient()

    def run(self, start_date: date | None = None, end_date: date | None = None) -> IngestionResult:
        end_date = end_date or date.today()
        start_date = start_date or (end_date - timedelta(days=9))

        if start_date > end_date:
            raise ValueError("start_date must be before or equal to end_date")

        with self._session_manager.session() as session:
            source_system = self._ensure_source_system(session)
            run = IngestionRun(
                source_system_id=source_system.id,
                status="running",
                started_at=datetime.now(UTC),
                metadata_json={"source_code": source_system.code, "start_date": start_date.isoformat(), "end_date": end_date.isoformat()},
            )
            session.add(run)
            session.commit()

            try:
                fetched_snapshot = self._snapshot_fetcher.fetch_report(start_date=start_date, end_date=end_date)
                parsed_report = parse_arce_current_calls(fetched_snapshot.body)
                snapshot_hash = hashlib.sha256(fetched_snapshot.body).hexdigest()
                payload_text = fetched_snapshot.body.decode("latin-1")

                snapshot = session.scalar(select(SourceSnapshot).where(SourceSnapshot.content_sha256 == snapshot_hash))
                if snapshot is None:
                    snapshot = SourceSnapshot(
                        source_system_id=source_system.id,
                        fetched_at=fetched_snapshot.fetched_at,
                        content_sha256=snapshot_hash,
                        payload_text=payload_text,
                        payload_bytes=len(fetched_snapshot.body),
                        metadata_json={
                            "request_url": fetched_snapshot.request_url,
                            "content_type": fetched_snapshot.content_type,
                            "encoding": "latin-1",
                            "report_generated_at": parsed_report.generated_at.isoformat() if parsed_report.generated_at else None,
                            "reported_count": parsed_report.reported_count,
                        },
                    )
                    session.add(snapshot)
                    session.flush()

                records_written = 0
                for record in parsed_report.records:
                    session.add(
                        RawRecord(
                            source_system_id=source_system.id,
                            source_snapshot_id=snapshot.id,
                            record_type="tender",
                            external_id=record.external_id,
                            content_sha256=hashlib.sha256(record.raw_xml.encode("utf-8")).hexdigest(),
                            payload_text=record.raw_xml,
                            metadata_json=record.metadata,
                        )
                    )

                    tender = session.scalar(select(Tender).where(Tender.external_id == record.external_id))
                    if tender is None:
                        tender = Tender(external_id=record.external_id, title=record.title)
                        session.add(tender)

                    tender.title = record.title
                    tender.summary = record.summary
                    tender.status = "active"
                    tender.published_at = record.published_at
                    tender.closing_at = record.closing_at
                    tender.procurement_method = record.procurement_method
                    tender.source_system_id = source_system.id
                    tender.source_snapshot_id = snapshot.id
                    tender.source_record_id = record.source_record_id
                    records_written += 1

                run.status = "completed"
                run.finished_at = datetime.now(UTC)
                run.source_snapshot_id = snapshot.id
                run.records_seen = len(parsed_report.records)
                run.records_written = records_written
                run.metadata_json = {
                    **run.metadata_json,
                    "snapshot_sha256": snapshot_hash,
                    "request_url": fetched_snapshot.request_url,
                }
                session.commit()
            except Exception as exc:
                run.status = "failed"
                run.finished_at = datetime.now(UTC)
                run.error_summary = str(exc)
                session.commit()
                raise

        return IngestionResult(
            ingestion_run_id=str(run.id),
            source_snapshot_id=str(run.source_snapshot_id),
            records_seen=run.records_seen,
            records_written=run.records_written,
            content_sha256=run.metadata_json["snapshot_sha256"],
        )

    def _ensure_source_system(self, session) -> SourceSystem:
        source_system = session.scalar(select(SourceSystem).where(SourceSystem.code == ARCE_SOURCE_CODE))
        if source_system is None:
            source_system = SourceSystem(code=ARCE_SOURCE_CODE, name=ARCE_SOURCE_NAME, base_url=ARCE_REPORT_URL, active=True)
            session.add(source_system)
            session.flush()
        return source_system
