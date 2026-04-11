from __future__ import annotations

from contextlib import contextmanager
from datetime import UTC, date, datetime

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from procurement_db.base import Base
from procurement_db.models import IngestionRun, RawRecord, SourceSnapshot, SourceSystem, Tender
from worker.arce_current_calls import FetchedSnapshot, IngestArceCurrentCallsService, parse_arce_current_calls


SAMPLE_ARCE_XML = """<?xml version="1.0" encoding="ISO-8859-1"?>
<reporte>
  <reporte_cabezal fecha_generado="07/04/2026 22:13" cant_compras="2" />
  <reporte_dato>
    <compra
      id_compra="33740"
      id_inciso="65"
      id_ue="1"
      num_compra="105431"
      anio_compra="2026"
      estado_compra="4"
      fecha_publicacion="31/03/2026 21:06"
      fecha_ult_mod_llamado="31/03/2026 23:12"
      id_tipocompra="LA"
      subtipo_compra="COM"
      objeto="Prueba con Apertura Electronica"
      fecha_hora_apertura="14/05/2026 12:00"
      fecha_hora_tope_entrega="14/05/2026 12:00"
    />
    <compra
      id_compra="33741"
      id_inciso="65"
      id_ue="1"
      num_compra="105432"
      anio_compra="2026"
      estado_compra="4"
      fecha_publicacion="31/03/2026 23:21"
      fecha_ult_mod_llamado="31/03/2026 23:39"
      id_tipocompra="CD"
      subtipo_compra="COM"
      objeto="Apertura presencial 105432"
      fecha_hora_apertura="14/05/2026 10:00"
      fecha_hora_tope_entrega="14/05/2026 10:00"
    />
  </reporte_dato>
</reporte>
""".encode("latin-1")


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


class StubSnapshotFetcher:
    def fetch_report(self, start_date: date, end_date: date) -> FetchedSnapshot:
        return FetchedSnapshot(
            request_url=f"https://example.test/arce?start={start_date.isoformat()}&end={end_date.isoformat()}",
            fetched_at=datetime(2026, 4, 7, 22, 13, tzinfo=UTC),
            content_type="text/xml",
            body=SAMPLE_ARCE_XML,
        )


def build_session_manager() -> StubSessionManager:
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return StubSessionManager(sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False))


def test_parse_arce_current_calls_report() -> None:
    report = parse_arce_current_calls(SAMPLE_ARCE_XML)

    assert report.reported_count == 2
    assert report.generated_at == datetime(2026, 4, 7, 22, 13, tzinfo=UTC)
    assert len(report.records) == 2
    assert report.records[0].external_id == "arce-current-calls:33740"
    assert report.records[0].procurement_method == "LA"
    assert report.records[1].closing_at == datetime(2026, 5, 14, 10, 0, tzinfo=UTC)


def test_ingestion_service_persists_snapshot_raw_records_and_tenders() -> None:
    session_manager = build_session_manager()
    service = IngestArceCurrentCallsService(session_manager=session_manager, snapshot_fetcher=StubSnapshotFetcher())

    result = service.run(start_date=date(2026, 3, 29), end_date=date(2026, 4, 7))

    assert result.records_seen == 2
    assert result.records_written == 2
    assert len(result.content_sha256) == 64

    with session_manager.session() as session:
        source_system = session.scalar(select(SourceSystem).where(SourceSystem.code == "arce_current_calls"))
        snapshot = session.scalar(select(SourceSnapshot))
        run = session.scalar(select(IngestionRun))
        raw_records = session.scalars(select(RawRecord).order_by(RawRecord.external_id)).all()
        tenders = session.scalars(select(Tender).order_by(Tender.external_id)).all()

    assert source_system is not None
    assert snapshot is not None
    assert snapshot.metadata_json["encoding"] == "latin-1"
    assert run is not None
    assert run.status == "completed"
    assert run.records_seen == 2
    assert len(raw_records) == 2
    assert raw_records[0].record_type == "tender"
    assert len(tenders) == 2
    assert tenders[0].status == "active"
    assert tenders[0].source_snapshot_id == snapshot.id
    assert tenders[1].procurement_method == "CD"
