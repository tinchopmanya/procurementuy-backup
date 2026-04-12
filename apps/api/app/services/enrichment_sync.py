from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import ssl
import zipfile
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from html import unescape
from typing import Iterable
from urllib.parse import quote_plus
from urllib.error import URLError
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

import certifi
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as postgresql_insert

from procurement_db.models import DgiCertificateCheck, FxRate, SourceSnapshot, SourceSystem, Supplier, SupplierAwardHistory, TcrResolution
from procurement_utils.settings import get_settings


RUPE_SOURCE_CODE = "rupe_snapshot"
RUPE_SOURCE_NAME = "RUPE snapshot"
RUPE_DEFAULT_PACKAGE_ID = "arce-registro-unico-de-proveedores-del-estado-rupe-2026"
RUPE_CKAN_URL = "https://catalogodatos.gub.uy/api/3/action/package_show?id={package_id}"

BCU_SOURCE_CODE = "bcu_fx_rates"
BCU_SOURCE_NAME = "BCU FX rates"
BCU_DEFAULT_URL = "https://www.bcu.gub.uy/Estadisticas-e-Indicadores/Paginas/Cotizaciones.aspx"

TCR_SOURCE_CODE = "tcr_resolutions"
TCR_SOURCE_NAME = "TCR resolutions"
TCR_SEARCH_URL = "https://www.tcr.gub.uy/resultado_busqueda.php?b={query}"
TCR_DETAIL_URL = "https://www.tcr.gub.uy/resoluciones_busqueda.php?id={resolution_id}"
TCR_BASE_URL = "https://www.tcr.gub.uy/"

DGI_WSDL_URL = "https://serviciosdp.dgi.gub.uy:6491/RUTWSPGetEntidad/servlet/arutpersonagetentidad"
ARCE_HISTORIC_SOURCE_CODE = "arce_ocds_historico"
ARCE_HISTORIC_SOURCE_NAME = "ARCE OCDS historico"
ARCE_HISTORIC_CKAN_URL = "https://catalogodatos.gub.uy/api/3/action/package_show?id={package_id}"


@dataclass(slots=True)
class SyncResult:
    source_code: str
    status: str
    records_seen: int
    records_written: int
    metadata: dict


def normalize_spaces(value: str | None) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def normalize_name(value: str | None) -> str | None:
    cleaned = normalize_spaces(value).upper()
    return cleaned or None


def digits_only(value: str | None) -> str:
    return re.sub(r"\D+", "", value or "")


def parse_decimal(value: str | None) -> float | None:
    cleaned = normalize_spaces(value).replace(".", "").replace(",", ".")
    if not cleaned:
        return None
    try:
        return float(cleaned)
    except ValueError:
        return None


def parse_uy_date(value: str | None) -> date | None:
    cleaned = normalize_spaces(value)
    if not cleaned:
        return None
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            continue
    return None


def strip_html(value: str | None) -> str:
    text = re.sub(r"<br\s*/?>", " ", value or "", flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    return normalize_spaces(unescape(text))


def absolute_url(url: str | None, *, base: str = TCR_BASE_URL) -> str | None:
    if not url:
        return None
    if url.startswith("http://") or url.startswith("https://"):
        return url
    return f"{base}{url.lstrip('/')}"


class ProcurementEnrichmentSyncService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager
        self._settings = get_settings()

    def sync_rupe_snapshot(self, package_id: str | None = None, limit: int | None = None) -> SyncResult:
        package_id = package_id or self._settings.rupe_dataset_package_id
        package_url = RUPE_CKAN_URL.format(package_id=package_id)
        package_payload = self._fetch_text(package_url, accept="application/json")
        package_json = json.loads(package_payload)
        resources = package_json.get("result", {}).get("resources", [])
        csv_resource = self._pick_rupe_resource(resources)
        if not csv_resource:
            raise LookupError("RUPE CSV resource not found")
        resource_url = csv_resource["url"]
        body = self._fetch_rupe_bytes(resource_url, referer=package_url)
        fetched_at = datetime.now(UTC)
        snapshot_hash = hashlib.sha256(body).hexdigest()
        payload_text = body.decode("utf-8-sig", errors="replace")

        with self._session_manager.session() as session:
            source_system = self._ensure_source_system(session, RUPE_SOURCE_CODE, RUPE_SOURCE_NAME, package_url)
            snapshot = self._get_or_create_snapshot(
                session,
                source_system_id=source_system.id,
                fetched_at=fetched_at,
                content_sha256=snapshot_hash,
                payload_text=payload_text,
                payload_bytes=len(body),
                metadata_json={
                    "package_id": package_id,
                    "package_url": package_url,
                    "resource_id": csv_resource.get("id"),
                    "resource_name": csv_resource.get("name"),
                    "resource_url": resource_url,
                    "resource_created": csv_resource.get("created"),
                    "resource_last_modified": csv_resource.get("last_modified"),
                    "resource_format": csv_resource.get("format"),
                },
            )
            records_seen = 0
            records_written = 0
            batch: list[dict] = []
            reader = csv.DictReader(io.StringIO(payload_text), delimiter=";")
            for row in reader:
                normalized = self._normalize_rupe_row(
                    row,
                    snapshot_id=snapshot.id,
                    fetched_at=fetched_at,
                    resource_url=resource_url,
                    resource_name=csv_resource.get("name"),
                )
                if normalized is None:
                    continue
                records_seen += 1
                if limit is not None and records_seen > limit:
                    break
                batch.append(normalized)
                if len(batch) >= self._settings.rupe_sync_batch_size:
                    records_written += self._upsert_rupe_batch(session, batch)
                    batch = []
            if batch:
                records_written += self._upsert_rupe_batch(session, batch)
            snapshot.metadata_json = {
                **snapshot.metadata_json,
                "records_seen": records_seen,
                "records_written": records_written,
                "limit_applied": limit,
                "sync_completed_at": datetime.now(UTC).isoformat(),
            }
            session.commit()

        return SyncResult(
            source_code=RUPE_SOURCE_CODE,
            status="ok",
            records_seen=records_seen,
            records_written=records_written,
            metadata={"snapshot_sha256": snapshot_hash, "resource_url": resource_url},
        )

    def sync_arce_awards_history(self, years: Iterable[int] | None = None, limit_files: int | None = None) -> SyncResult:
        package_id = self._settings.arce_historic_dataset_package_id
        package_url = ARCE_HISTORIC_CKAN_URL.format(package_id=package_id)
        package_payload = self._fetch_text(package_url, accept="application/json")
        package_json = json.loads(package_payload)
        resources = package_json.get("result", {}).get("resources", [])
        selected_resources = self._pick_arce_historic_resources(resources, years)
        if not selected_resources:
            raise LookupError("ARCE historic OCDS resources not found")
        if limit_files is not None:
            selected_resources = selected_resources[:limit_files]

        records_seen = 0
        records_written = 0
        processed_years: list[int] = []
        with self._session_manager.session() as session:
            source_system = self._ensure_source_system(session, ARCE_HISTORIC_SOURCE_CODE, ARCE_HISTORIC_SOURCE_NAME, package_url)
            for resource in selected_resources:
                resource_url = resource["url"]
                body = self._fetch_bytes(resource_url)
                fetched_at = datetime.now(UTC)
                snapshot_hash = hashlib.sha256(body).hexdigest()
                snapshot = self._get_or_create_snapshot(
                    session,
                    source_system_id=source_system.id,
                    fetched_at=fetched_at,
                    content_sha256=snapshot_hash,
                    payload_text=f"ZIP::{resource.get('name')}",
                    payload_bytes=len(body),
                    metadata_json={
                        "package_id": package_id,
                        "package_url": package_url,
                        "resource_id": resource.get("id"),
                        "resource_name": resource.get("name"),
                        "resource_url": resource_url,
                        "resource_last_modified": resource.get("last_modified"),
                        "resource_format": resource.get("format"),
                    },
                )
                zip_buffer = io.BytesIO(body)
                with zipfile.ZipFile(zip_buffer) as archive:
                    file_names = [name for name in archive.namelist() if name.endswith(".json") and "/a-" in name]
                    batch: list[dict] = []
                    for file_name in file_names:
                        with archive.open(file_name) as handle:
                            package = json.load(handle)
                        for release in package.get("releases", []):
                            normalized_rows = self._normalize_award_release(
                                release,
                                session=session,
                                source_system_id=source_system.id,
                                source_snapshot_id=snapshot.id,
                                source_file_name=file_name,
                                source_url=resource_url,
                            )
                            if not normalized_rows:
                                continue
                            records_seen += len(normalized_rows)
                            batch.extend(normalized_rows)
                            if len(batch) >= 2000:
                                records_written += self._upsert_award_history_batch(session, batch)
                                self._upsert_suppliers_from_awards(session, batch)
                                batch = []
                    if batch:
                        records_written += self._upsert_award_history_batch(session, batch)
                        self._upsert_suppliers_from_awards(session, batch)
                snapshot.metadata_json = {
                    **snapshot.metadata_json,
                    "records_seen": records_seen,
                    "records_written": records_written,
                    "sync_completed_at": datetime.now(UTC).isoformat(),
                }
                processed_year = self._resource_year(resource)
                if processed_year is not None:
                    processed_years.append(processed_year)
            session.commit()

        return SyncResult(
            source_code=ARCE_HISTORIC_SOURCE_CODE,
            status="ok",
            records_seen=records_seen,
            records_written=records_written,
            metadata={"years": sorted(set(processed_years)), "package_id": package_id},
        )

    def sync_bcu_fx_rates(self) -> SyncResult:
        source_url = self._settings.bcu_fx_url
        html, transport_mode = self._fetch_text_with_transport(source_url, allow_insecure_retry=True)
        fetched_at = datetime.now(UTC)
        snapshot_hash = hashlib.sha256(html.encode("utf-8")).hexdigest()
        rate_date_match = re.search(r"cierre del\s+(\d{2}/\d{2}/\d{4})", html, flags=re.IGNORECASE)
        rate_date = parse_uy_date(rate_date_match.group(1) if rate_date_match else None) or fetched_at.date()
        patterns = {
            "USD": [
                r"US\$\s*Prom\.\s*Fdo\.\s*</span>.*?class=\"valor\">([^<]+)<",
                r"US\$\s*(?:Prom\.\s*Fdo\.|Bill.*?)\s*</td>\s*<td[^>]*>\s*([^<]+)<",
            ],
            "EUR": [
                r"Euro\s*</span>.*?class=\"valor\">([^<]+)<",
                r"Euro\s*</td>\s*<td[^>]*>\s*([^<]+)<",
            ],
            "ARS": [
                r"Peso\s*Arg\.\s*Billete\s*</span>.*?class=\"valor\">([^<]+)<",
                r"(?:Peso\s*Arg\.?|Peso\s*Argentino).*?</td>\s*<td[^>]*>\s*([^<]+)<",
            ],
            "BRL": [
                r"Real\s*Billete\s*</span>.*?class=\"valor\">([^<]+)<",
                r"(?:Real|R\$).*?</td>\s*<td[^>]*>\s*([^<]+)<",
            ],
        }
        extracted: dict[str, float] = {}
        for currency, options in patterns.items():
            for pattern in options:
                match = re.search(pattern, html, flags=re.IGNORECASE | re.DOTALL)
                value = parse_decimal(match.group(1) if match else None)
                if value is not None:
                    extracted[currency] = value
                    break

        with self._session_manager.session() as session:
            source_system = self._ensure_source_system(session, BCU_SOURCE_CODE, BCU_SOURCE_NAME, source_url)
            snapshot = self._get_or_create_snapshot(
                session,
                source_system_id=source_system.id,
                fetched_at=fetched_at,
                content_sha256=snapshot_hash,
                payload_text=html,
                payload_bytes=len(html.encode("utf-8")),
                metadata_json={
                    "source_url": source_url,
                    "rate_date": rate_date.isoformat(),
                    "transport_mode": transport_mode,
                },
            )
            records_written = 0
            for currency_code, rate_to_uyu in extracted.items():
                rate = session.scalar(
                    select(FxRate).where(
                        FxRate.rate_date == rate_date,
                        FxRate.currency_code == currency_code,
                        FxRate.rate_kind == "closing",
                    )
                )
                if rate is None:
                    rate = FxRate(
                        rate_date=rate_date,
                        currency_code=currency_code,
                        rate_kind="closing",
                        source_name="BCU",
                    )
                    session.add(rate)
                rate.rate_to_uyu = rate_to_uyu
                rate.source_url = source_url
                rate.source_snapshot_id = snapshot.id
                rate.metadata_json = {"source_url": source_url, "transport_mode": transport_mode}
                records_written += 1
            session.commit()

        return SyncResult(
            source_code=BCU_SOURCE_CODE,
            status="ok",
            records_seen=len(extracted),
            records_written=len(extracted),
            metadata={
                "rate_date": rate_date.isoformat(),
                "currencies": sorted(extracted),
                "transport_mode": transport_mode,
            },
        )

    def sync_tcr_resolutions(self, queries: Iterable[str] | None = None, limit_per_query: int = 20) -> SyncResult:
        query_terms = [term for term in (queries or self._default_tcr_queries()) if normalize_spaces(term)]
        records_seen = 0
        records_written = 0
        fetched_urls: list[str] = []
        with self._session_manager.session() as session:
            source_system = self._ensure_source_system(session, TCR_SOURCE_CODE, TCR_SOURCE_NAME, TCR_BASE_URL)
            for query in query_terms:
                search_url = TCR_SEARCH_URL.format(query=quote_plus(query))
                html = self._fetch_text(search_url)
                fetched_urls.append(search_url)
                snapshot = self._get_or_create_snapshot(
                    session,
                    source_system_id=source_system.id,
                    fetched_at=datetime.now(UTC),
                    content_sha256=hashlib.sha256(html.encode("utf-8")).hexdigest(),
                    payload_text=html,
                    payload_bytes=len(html.encode("utf-8")),
                    metadata_json={"query": query, "search_url": search_url},
                )
                for item in self._parse_tcr_search_results(html)[:limit_per_query]:
                    records_seen += 1
                    detail_url = TCR_DETAIL_URL.format(resolution_id=item["external_id"])
                    detail_html = self._fetch_text(detail_url)
                    detail = self._parse_tcr_detail(item["external_id"], detail_html)
                    resolution = session.scalar(select(TcrResolution).where(TcrResolution.external_id == item["external_id"]))
                    if resolution is None:
                        resolution = TcrResolution(external_id=item["external_id"], title=detail["title"] or item["title"])
                        session.add(resolution)
                    resolution.title = detail["title"] or item["title"]
                    resolution.resolution_date = detail["resolution_date"] or item["resolution_date"]
                    resolution.organization_name = detail["organization_name"] or item["organization_name"]
                    resolution.organization_normalized = normalize_name(resolution.organization_name)
                    resolution.topic = detail["topic"] or item["topic"]
                    resolution.summary = detail["summary"] or item["summary"]
                    resolution.source_url = detail["source_url"] or detail_url
                    resolution.pdf_url = detail["pdf_url"]
                    resolution.source_snapshot_id = snapshot.id
                    resolution.metadata_json = {"query": query, "search_url": search_url}
                    records_written += 1
            session.commit()

        return SyncResult(
            source_code=TCR_SOURCE_CODE,
            status="ok",
            records_seen=records_seen,
            records_written=records_written,
            metadata={"queries": query_terms, "fetched_urls": fetched_urls[:5]},
        )

    def sync_dgi_certificate_status(self, tax_ids: Iterable[str] | None = None, limit: int = 10, force: bool = False) -> SyncResult:
        candidate_tax_ids = list(tax_ids or self._default_dgi_tax_ids(limit))
        records_seen = 0
        records_written = 0
        now = datetime.now(UTC)
        ttl = timedelta(hours=self._settings.dgi_cache_ttl_hours)
        with self._session_manager.session() as session:
            for tax_id in candidate_tax_ids[:limit]:
                normalized_tax_id = digits_only(tax_id)
                if not normalized_tax_id:
                    continue
                supplier = session.scalar(select(Supplier).where(Supplier.tax_id == normalized_tax_id))
                latest_check = session.scalar(
                    select(DgiCertificateCheck)
                    .where(DgiCertificateCheck.tax_id == normalized_tax_id)
                    .order_by(DgiCertificateCheck.checked_at.desc())
                    .limit(1)
                )
                latest_checked_at = latest_check.checked_at if latest_check is not None else None
                if latest_checked_at is not None and latest_checked_at.tzinfo is None:
                    latest_checked_at = latest_checked_at.replace(tzinfo=UTC)
                if latest_checked_at is not None and not force and latest_checked_at >= now - ttl:
                    continue
                records_seen += 1
                result = self._lookup_dgi_certificate(normalized_tax_id)
                check = DgiCertificateCheck(
                    supplier_id=supplier.id if supplier else None,
                    tax_id=normalized_tax_id,
                    status=result["status"],
                    issue_date=result.get("issue_date"),
                    expiry_date=result.get("expiry_date"),
                    denomination=result.get("denomination"),
                    fiscal_address=result.get("fiscal_address"),
                    checked_at=now,
                    query_mode=result.get("query_mode", "live_soap"),
                    source_url=result.get("source_url"),
                    response_payload=result.get("response_payload"),
                    error_detail=result.get("error_detail"),
                )
                session.add(check)
                if supplier is not None:
                    supplier.dgi_cert_status = check.status
                    supplier.dgi_cert_issue_date = check.issue_date
                    supplier.dgi_cert_expiry_date = check.expiry_date
                    supplier.dgi_denomination = check.denomination
                    supplier.dgi_fiscal_address = check.fiscal_address
                    supplier.dgi_checked_at = check.checked_at
                records_written += 1
            session.commit()

        return SyncResult(
            source_code="dgi_certificate_status",
            status="ok",
            records_seen=records_seen,
            records_written=records_written,
            metadata={"tax_ids": candidate_tax_ids[:limit]},
        )

    def _lookup_dgi_certificate(self, tax_id: str) -> dict:
        envelope = f"""<?xml version="1.0" encoding="UTF-8"?>
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/" xmlns:ws="RUTWSPGetEntidad">
  <soapenv:Header/>
  <soapenv:Body>
    <ws:RUTWSPGetEntidad.Execute>
      <ws:Ruc>{tax_id}</ws:Ruc>
    </ws:RUTWSPGetEntidad.Execute>
  </soapenv:Body>
</soapenv:Envelope>"""
        request = Request(
            self._settings.dgi_wsdl_url,
            data=envelope.encode("utf-8"),
            headers={"Content-Type": "text/xml; charset=utf-8", "SOAPAction": "Execute"},
            method="POST",
        )
        response_payload = ""
        try:
            with urlopen(request, timeout=self._settings.http_timeout_seconds, context=self._ssl_context()) as response:
                response_payload = response.read().decode("utf-8", errors="replace")
        except Exception as exc:
            payload_text = getattr(exc, "read", lambda: b"")()
            response_payload = payload_text.decode("utf-8", errors="replace") if payload_text else ""
            message = response_payload or str(exc)
            status = self._classify_dgi_message(message)
            return {
                "status": status,
                "query_mode": "live_soap",
                "source_url": self._settings.dgi_wsdl_url,
                "response_payload": response_payload[:4000],
                "error_detail": message[:1000],
            }

        return self._parse_dgi_response(response_payload)

    def _parse_dgi_response(self, payload: str) -> dict:
        try:
            root = ET.fromstring(payload)
        except ET.ParseError:
            return {
                "status": "response_unclassified",
                "query_mode": "live_soap",
                "source_url": self._settings.dgi_wsdl_url,
                "response_payload": payload[:4000],
                "error_detail": "invalid_xml",
            }
        text_payload = " ".join(root.itertext())
        status = self._classify_dgi_message(text_payload)
        return {
            "status": status,
            "query_mode": "live_soap",
            "source_url": self._settings.dgi_wsdl_url,
            "response_payload": payload[:4000],
            "error_detail": normalize_spaces(text_payload)[:1000],
        }

    def _classify_dgi_message(self, message: str | None) -> str:
        cleaned = normalize_spaces(message)
        if "No signature in message" in cleaned:
            return "integration_blocked_signature_required"
        if "Internal Error" in cleaned or "<faultcode>" in cleaned or "Fault" in cleaned:
            return "official_service_fault"
        if not cleaned:
            return "lookup_failed"
        return "response_unclassified"

    def _pick_rupe_resource(self, resources: list[dict]) -> dict | None:
        csv_resources = [item for item in resources if str(item.get("format", "")).lower() == "csv" and item.get("url")]
        if not csv_resources:
            return None
        csv_resources.sort(key=lambda item: item.get("last_modified") or item.get("created") or "", reverse=True)
        return csv_resources[0]

    def _pick_arce_historic_resources(self, resources: list[dict], years: Iterable[int] | None) -> list[dict]:
        selected_years = {int(year) for year in years} if years else None
        candidates = [item for item in resources if item.get("url") and "ocds-" in str(item.get("url"))]
        if selected_years is not None:
            candidates = [item for item in candidates if self._resource_year(item) in selected_years]
        candidates.sort(key=lambda item: self._resource_year(item) or 0, reverse=True)
        return candidates

    def _resource_year(self, resource: dict) -> int | None:
        match = re.search(r"(20\d{2})", str(resource.get("name") or resource.get("url") or ""))
        return int(match.group(1)) if match else None

    def _default_tcr_queries(self) -> list[str]:
        with self._session_manager.session() as session:
            organization_names = [
                row[0]
                for row in session.execute(
                    select(func.distinct(Supplier.rupe_department)).where(Supplier.rupe_department.is_not(None)).limit(2)
                ).all()
                if row[0]
            ]
        return ["Ministerio", "Licitacion", *organization_names]

    def _default_dgi_tax_ids(self, limit: int) -> list[str]:
        with self._session_manager.session() as session:
            return [item.tax_id for item in session.scalars(select(Supplier).order_by(Supplier.created_at.asc()).limit(limit)).all()]

    def _parse_tcr_search_results(self, html: str) -> list[dict]:
        items: list[dict] = []
        blocks = re.split(r"(?=resoluciones_busqueda\.php\?id=\d+)", html, flags=re.IGNORECASE)
        for block in blocks:
            id_match = re.search(r"resoluciones_busqueda\.php\?id=(\d+)", block, flags=re.IGNORECASE)
            if not id_match:
                continue
            external_id = id_match.group(1)
            date_match = re.search(r"Fecha Resoluci[oó]n(?:</span>)?\s*([0-9]{2}/[0-9]{2}/[0-9]{4})", block, flags=re.IGNORECASE)
            organization_match = re.search(r"Organismo(?:</span>)?\s*([^<]+)", block, flags=re.IGNORECASE)
            topic_match = re.search(r"Tema(?:</span>)?\s*([^<]+)", block, flags=re.IGNORECASE)
            summary_match = re.search(r"<p>(.*?)</p>", block, flags=re.IGNORECASE | re.DOTALL)
            items.append(
                {
                    "external_id": external_id,
                    "resolution_date": parse_uy_date(date_match.group(1) if date_match else None),
                    "title": f"Resolucion TCR {external_id}",
                    "organization_name": strip_html(organization_match.group(1) if organization_match else None),
                    "topic": strip_html(topic_match.group(1) if topic_match else None),
                    "summary": strip_html(summary_match.group(1) if summary_match else None),
                }
            )
        return items

    def _parse_tcr_detail(self, external_id: str, html: str) -> dict:
        title_match = re.search(r"<h1[^>]*>(.*?)</h1>", html, flags=re.IGNORECASE | re.DOTALL)
        date_match = re.search(r"Fecha Resoluci[oó]n\s*([0-9]{2}/[0-9]{2}/[0-9]{4})", html, flags=re.IGNORECASE)
        organization_match = re.search(
            r"Fecha Resoluci[oó]n\s*[0-9]{2}/[0-9]{2}/[0-9]{4}</div><br\s*/?><br\s*/?>\s*<div[^>]*>\s*(.*?)\s*</div>",
            html,
            flags=re.IGNORECASE | re.DOTALL,
        )
        topic_match = re.search(
            r"Fecha Resoluci[oó]n\s*[0-9]{2}/[0-9]{2}/[0-9]{4}.*?</div><br\s*/?>\s*<div[^>]*>.*?</div><br\s*/?>\s*<div[^>]*>\s*(.*?)\s*</div>",
            html,
            flags=re.IGNORECASE | re.DOTALL,
        )
        summary_match = re.search(r"<p>\s*<p>\s*(.*?)</p>", html, flags=re.IGNORECASE | re.DOTALL)
        pdf_match = re.search(r"href=\"([^\"]*resoluciones_[^\"]+\.pdf)\"", html, flags=re.IGNORECASE)
        return {
            "external_id": external_id,
            "title": strip_html(title_match.group(1)) if title_match else f"Resolucion TCR {external_id}",
            "resolution_date": parse_uy_date(date_match.group(1) if date_match else None),
            "organization_name": strip_html(organization_match.group(1) if organization_match else None),
            "topic": strip_html(topic_match.group(1) if topic_match else None),
            "summary": strip_html(summary_match.group(1) if summary_match else None),
            "pdf_url": absolute_url(pdf_match.group(1) if pdf_match else None),
            "source_url": TCR_DETAIL_URL.format(resolution_id=external_id),
        }

    def _ensure_source_system(self, session, code: str, name: str, base_url: str) -> SourceSystem:
        source_system = session.scalar(select(SourceSystem).where(SourceSystem.code == code))
        if source_system is None:
            source_system = SourceSystem(code=code, name=name, base_url=base_url, active=True)
            session.add(source_system)
            session.flush()
        return source_system

    def _get_or_create_snapshot(
        self,
        session,
        *,
        source_system_id,
        fetched_at: datetime,
        content_sha256: str,
        payload_text: str,
        payload_bytes: int,
        metadata_json: dict,
    ) -> SourceSnapshot:
        snapshot = session.scalar(select(SourceSnapshot).where(SourceSnapshot.content_sha256 == content_sha256))
        if snapshot is None:
            snapshot = SourceSnapshot(
                source_system_id=source_system_id,
                fetched_at=fetched_at,
                content_sha256=content_sha256,
                payload_text=payload_text,
                payload_bytes=payload_bytes,
                metadata_json=metadata_json,
            )
            session.add(snapshot)
            session.flush()
        return snapshot

    def _normalize_rupe_row(
        self,
        row: dict,
        *,
        snapshot_id,
        fetched_at: datetime,
        resource_url: str,
        resource_name: str | None,
    ) -> dict | None:
        tax_id = digits_only(
            row.get("RUT")
            or row.get("Identificación")
            or row.get("Identificacion")
            or row.get("identificacion_prov")
        )
        if not tax_id:
            return None
        name = normalize_spaces(
            row.get("Denominación Social")
            or row.get("Denominacion Social")
            or row.get("denominacion_social_prov")
        )
        return {
            "tax_id": tax_id,
            "identity_source": "rupe",
            "name": name or None,
            "normalized_name": normalize_name(name),
            "rupe_status": normalize_spaces(row.get("Estado") or row.get("estado_prov")) or None,
            "rupe_country": normalize_spaces(row.get("País") or row.get("Pais") or row.get("pais_prov")) or None,
            "rupe_address": normalize_spaces(row.get("Domicilio Fiscal") or row.get("domicilio_fiscal")) or None,
            "rupe_locality": normalize_spaces(row.get("Localidad") or row.get("localidad_prov")) or None,
            "rupe_department": normalize_spaces(row.get("Departamento") or row.get("departamento_prov")) or None,
            "rupe_snapshot_id": snapshot_id,
            "rupe_raw_record_id": None,
            "rupe_updated_at": fetched_at,
            "rupe_metadata_json": {
                "snapshot_fetched_at": fetched_at.isoformat(),
                "resource_url": resource_url,
                "resource_name": resource_name,
            },
        }

    def _normalize_award_release(
        self,
        release: dict,
        *,
        session,
        source_system_id,
        source_snapshot_id,
        source_file_name: str,
        source_url: str,
    ) -> list[dict]:
        buyer_name = normalize_spaces((release.get("buyer") or {}).get("name"))
        award_rows: list[dict] = []
        for award in release.get("awards") or []:
            suppliers = award.get("suppliers") or []
            amount, amount_currency, amount_calc_mode = self._award_amount_from_payload(award)
            award_date = self._parse_datetime(award.get("date") or release.get("date"))
            amount_uyu, amount_uyu_rate_date = self._convert_award_amount_to_uyu(
                session,
                amount,
                amount_currency,
                award_date.date() if award_date else None,
            )
            award_document_url = None
            for document in award.get("documents") or []:
                if document.get("url"):
                    award_document_url = document["url"]
                    break
            for supplier in suppliers:
                tax_id = digits_only(supplier.get("id") or supplier.get("name"))
                if not tax_id:
                    continue
                supplier_name = normalize_spaces(supplier.get("name"))
                award_rows.append(
                    {
                        "supplier_tax_id": tax_id,
                        "supplier_name": supplier_name or None,
                        "supplier_normalized_name": normalize_name(supplier_name),
                        "buyer_name": buyer_name or None,
                        "buyer_normalized_name": normalize_name(buyer_name),
                        "ocid": release.get("ocid") or release.get("id"),
                        "release_id": release.get("id"),
                        "award_id": str(award.get("id") or supplier.get("id") or tax_id),
                        "award_title": normalize_spaces(award.get("title")) or None,
                        "award_status": normalize_spaces(award.get("status")) or None,
                        "award_date": award_date,
                        "amount": amount,
                        "amount_currency": amount_currency,
                        "amount_uyu": amount_uyu,
                        "amount_uyu_rate_date": amount_uyu_rate_date,
                        "amount_calc_mode": amount_calc_mode,
                        "source_system_id": source_system_id,
                        "source_snapshot_id": source_snapshot_id,
                        "source_file_name": source_file_name,
                        "source_url": source_url,
                        "award_document_url": award_document_url,
                        "metadata_json": {
                            "tag": release.get("tag"),
                            "initiation_type": release.get("initiationType"),
                            "buyer_id": (release.get("buyer") or {}).get("id"),
                        },
                    }
                )
        return award_rows

    def _award_amount_from_payload(self, award: dict) -> tuple[float | None, str | None, str | None]:
        value = award.get("value") or {}
        if value.get("amount") is not None:
            return float(value["amount"]), normalize_spaces(value.get("currency")) or None, "award_value"
        total = 0.0
        currency = None
        found = False
        for item in award.get("items") or []:
            unit_value = ((item.get("unit") or {}).get("value") or {})
            amount = unit_value.get("amount")
            item_currency = normalize_spaces(unit_value.get("currency")) or None
            quantity = item.get("quantity")
            if amount is None or quantity is None:
                continue
            if currency and item_currency and item_currency != currency:
                return None, None, "mixed_item_currencies"
            currency = item_currency or currency
            total += float(amount) * float(quantity)
            found = True
        if not found:
            return None, None, None
        return round(total, 2), currency, "items_sum"

    def _convert_award_amount_to_uyu(self, session, amount: float | None, currency: str | None, reference_date: date | None) -> tuple[float | None, date | None]:
        if amount is None or not currency:
            return None, None
        currency_code = currency.upper()
        if currency_code == "UYU":
            return amount, reference_date
        if currency_code in {"UI", "UR"} or reference_date is None:
            return None, None
        rate = session.scalar(
            select(FxRate)
            .where(FxRate.rate_date == reference_date, FxRate.currency_code == currency_code, FxRate.rate_kind == "closing")
            .limit(1)
        )
        if rate is None:
            return None, None
        return round(amount * rate.rate_to_uyu, 2), rate.rate_date

    def _parse_datetime(self, value: str | None) -> datetime | None:
        cleaned = normalize_spaces(value)
        if not cleaned:
            return None
        if cleaned.endswith("Z"):
            cleaned = cleaned.replace("Z", "+00:00")
        try:
            parsed = datetime.fromisoformat(cleaned)
        except ValueError:
            return None
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=UTC)
        return parsed

    def _upsert_award_history_batch(self, session, rows: list[dict]) -> int:
        if not rows:
            return 0
        deduped_rows = list({(row["ocid"], row["award_id"], row["supplier_tax_id"]): row for row in rows}.values())
        if session.bind.dialect.name == "postgresql":
            sample_columns = max(1, len(deduped_rows[0]))
            max_rows_per_statement = max(1, 60000 // sample_columns)
            for start in range(0, len(deduped_rows), max_rows_per_statement):
                chunk = deduped_rows[start : start + max_rows_per_statement]
                statement = postgresql_insert(SupplierAwardHistory).values(chunk)
                update_columns = {
                    "supplier_name": statement.excluded.supplier_name,
                    "supplier_normalized_name": statement.excluded.supplier_normalized_name,
                    "buyer_name": statement.excluded.buyer_name,
                    "buyer_normalized_name": statement.excluded.buyer_normalized_name,
                    "release_id": statement.excluded.release_id,
                    "award_title": statement.excluded.award_title,
                    "award_status": statement.excluded.award_status,
                    "award_date": statement.excluded.award_date,
                    "amount": statement.excluded.amount,
                    "amount_currency": statement.excluded.amount_currency,
                    "amount_uyu": statement.excluded.amount_uyu,
                    "amount_uyu_rate_date": statement.excluded.amount_uyu_rate_date,
                    "amount_calc_mode": statement.excluded.amount_calc_mode,
                    "source_system_id": statement.excluded.source_system_id,
                    "source_snapshot_id": statement.excluded.source_snapshot_id,
                    "source_file_name": statement.excluded.source_file_name,
                    "source_url": statement.excluded.source_url,
                    "award_document_url": statement.excluded.award_document_url,
                    "metadata_json": statement.excluded.metadata_json,
                }
                session.execute(
                    statement.on_conflict_do_update(
                        index_elements=[
                            SupplierAwardHistory.ocid,
                            SupplierAwardHistory.award_id,
                            SupplierAwardHistory.supplier_tax_id,
                        ],
                        set_=update_columns,
                    )
                )
            session.flush()
            return len(deduped_rows)

        existing = {
            (item.ocid, item.award_id, item.supplier_tax_id): item
            for item in session.scalars(select(SupplierAwardHistory)).all()
        }
        for row in deduped_rows:
            current = existing.get((row["ocid"], row["award_id"], row["supplier_tax_id"]))
            if current is None:
                session.add(SupplierAwardHistory(**row))
                continue
            for field, value in row.items():
                setattr(current, field, value)
        session.flush()
        return len(deduped_rows)

    def _upsert_suppliers_from_awards(self, session, rows: list[dict]) -> None:
        supplier_rows = []
        for row in rows:
            supplier_rows.append(
                {
                    "tax_id": row["supplier_tax_id"],
                    "identity_source": "arce_awards_history",
                    "name": row["supplier_name"],
                    "normalized_name": row["supplier_normalized_name"],
                    "last_activity_at": row["award_date"],
                }
            )
        if not supplier_rows:
            return
        deduped = list({row["tax_id"]: row for row in supplier_rows}.values())
        existing = {
            item.tax_id: item
            for item in session.scalars(select(Supplier).where(Supplier.tax_id.in_([row["tax_id"] for row in deduped]))).all()
        }
        for row in deduped:
            supplier = existing.get(row["tax_id"])
            if supplier is None:
                session.add(Supplier(**row))
                continue
            supplier.name = supplier.name or row["name"]
            supplier.normalized_name = supplier.normalized_name or row["normalized_name"]
            supplier.identity_source = supplier.identity_source or row["identity_source"]
            if row["last_activity_at"] and (supplier.last_activity_at is None or row["last_activity_at"] > supplier.last_activity_at):
                supplier.last_activity_at = row["last_activity_at"]
        session.flush()

    def _upsert_rupe_batch(self, session, rows: list[dict]) -> int:
        if not rows:
            return 0
        deduped_rows = list({row["tax_id"]: row for row in rows}.values())
        if session.bind.dialect.name == "postgresql":
            sample_columns = max(1, len(deduped_rows[0]))
            max_rows_per_statement = max(1, 60000 // sample_columns)
            for start in range(0, len(deduped_rows), max_rows_per_statement):
                chunk = deduped_rows[start : start + max_rows_per_statement]
                statement = postgresql_insert(Supplier).values(chunk)
                update_columns = {
                    "identity_source": statement.excluded.identity_source,
                    "name": statement.excluded.name,
                    "normalized_name": statement.excluded.normalized_name,
                    "rupe_status": statement.excluded.rupe_status,
                    "rupe_country": statement.excluded.rupe_country,
                    "rupe_address": statement.excluded.rupe_address,
                    "rupe_locality": statement.excluded.rupe_locality,
                    "rupe_department": statement.excluded.rupe_department,
                    "rupe_snapshot_id": statement.excluded.rupe_snapshot_id,
                    "rupe_raw_record_id": statement.excluded.rupe_raw_record_id,
                    "rupe_updated_at": statement.excluded.rupe_updated_at,
                    "rupe_metadata_json": statement.excluded.rupe_metadata_json,
                }
                session.execute(statement.on_conflict_do_update(index_elements=[Supplier.tax_id], set_=update_columns))
            session.flush()
            return len(deduped_rows)

        tax_ids = [row["tax_id"] for row in deduped_rows]
        existing = {
            item.tax_id: item
            for item in session.scalars(select(Supplier).where(Supplier.tax_id.in_(tax_ids))).all()
        }
        for row in deduped_rows:
            supplier = existing.get(row["tax_id"])
            if supplier is None:
                session.add(Supplier(**row))
                continue
            for field, value in row.items():
                setattr(supplier, field, value)
        session.flush()
        return len(deduped_rows)

    def _fetch_text(self, url: str, accept: str | None = None) -> str:
        text, _ = self._fetch_text_with_transport(url, accept=accept)
        return text

    def _fetch_text_with_transport(
        self,
        url: str,
        accept: str | None = None,
        *,
        allow_insecure_retry: bool = False,
    ) -> tuple[str, str]:
        body, transport_mode, charset = self._fetch_response_bytes(
            url,
            headers={**({"Accept": accept} if accept else {}), "User-Agent": "procurementuy/0.1"},
            allow_insecure_retry=allow_insecure_retry,
        )
        return body.decode(charset or "utf-8", errors="replace"), transport_mode

    def _fetch_bytes(self, url: str) -> bytes:
        body, _, _ = self._fetch_response_bytes(url, headers={"User-Agent": "procurementuy/0.1"})
        return body

    def _fetch_rupe_bytes(self, url: str, *, referer: str) -> bytes:
        header_sets = [
            {"User-Agent": "procurementuy/0.1", "Accept": "text/csv,application/octet-stream;q=0.9,*/*;q=0.8", "Referer": referer},
            {"User-Agent": "procurementuy/0.1", "Accept": "text/csv,*/*", "Referer": "https://catalogodatos.gub.uy/"},
            {"User-Agent": "Mozilla/5.0 (compatible; procurementuy/0.1)", "Accept": "text/csv,*/*", "Referer": referer},
        ]
        last_body = b""
        for headers in header_sets:
            body, _, _ = self._fetch_response_bytes(url, headers=headers)
            last_body = body
            if not self._looks_like_html_security_page(body):
                return body
        return last_body

    def _fetch_response_bytes(
        self,
        url: str,
        *,
        headers: dict[str, str],
        allow_insecure_retry: bool = False,
    ) -> tuple[bytes, str, str | None]:
        request = Request(url, headers=headers)
        try:
            with urlopen(request, timeout=self._settings.http_timeout_seconds, context=self._ssl_context()) as response:
                return response.read(), "verified_tls", response.headers.get_content_charset()
        except URLError as exc:
            if not allow_insecure_retry or not isinstance(exc.reason, ssl.SSLCertVerificationError):
                raise
            with urlopen(request, timeout=self._settings.http_timeout_seconds, context=ssl._create_unverified_context()) as response:
                return response.read(), "degraded_unverified_tls", response.headers.get_content_charset()

    def _ssl_context(self) -> ssl.SSLContext:
        return ssl.create_default_context(cafile=certifi.where())

    def _looks_like_html_security_page(self, body: bytes) -> bool:
        preview = body[:2048].decode("utf-8", errors="replace").lower()
        return "<!doctype html" in preview or "<html" in preview or "error de seguridad" in preview
