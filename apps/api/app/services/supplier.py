from __future__ import annotations

import uuid
from collections import Counter, defaultdict
from datetime import date, datetime

from sqlalchemy import desc, func, or_, select

from app.schemas.supplier import (
    SupplierAwardItem,
    SupplierAwardsResponse,
    SupplierDetailResponse,
    SupplierEvidenceItem,
    SupplierFrequentItem,
    SupplierListItem,
)
from app.schemas.tender import TenderEnrichmentResponse, TenderSupplierSummary, TenderTcrSignalItem
from procurement_db.models import Document, DgiCertificateCheck, ExtractedFact, FxRate, Supplier, TcrResolution, Tender


SUPPLIER_TAX_FACTS = ("supplier_tax_id", "award_supplier_tax_id")
SUPPLIER_NAME_FACTS = ("supplier_name", "award_supplier_name")


def normalize_spaces(value: str | None) -> str:
    return " ".join((value or "").split()).strip()


def normalize_name(value: str | None) -> str | None:
    cleaned = normalize_spaces(value).upper()
    return cleaned or None


def normalize_currency(unit: str | None) -> str | None:
    if not unit:
        return None
    mapping = {"uyu": "UYU", "usd": "USD", "eur": "EUR", "ars": "ARS", "brl": "BRL", "ui": "UI", "ur": "UR"}
    return mapping.get(unit.lower(), unit.upper())


def amount_fact_for_rows(rows) -> tuple[float | None, str | None]:
    for row in rows:
        if row.fact_name != "amount_reference":
            continue
        return row.fact_value_num, normalize_currency(row.unit)
    return None, None


def organization_name_for_rows(rows) -> str | None:
    for row in rows:
        if row.fact_name == "organismo":
            return row.fact_value_text or row.fact_value
    return None


def supplier_pairs_for_rows(rows) -> list[tuple[str, str | None, str]]:
    tax_ids = []
    names_by_prefix: dict[str, str] = {}
    for row in rows:
        if row.fact_name in SUPPLIER_NAME_FACTS:
            prefix = "award" if row.fact_name.startswith("award_") else "base"
            names_by_prefix[prefix] = row.fact_value_text or row.fact_value
        if row.fact_name in SUPPLIER_TAX_FACTS:
            prefix = "award" if row.fact_name.startswith("award_") else "base"
            tax_ids.append((row.fact_value, names_by_prefix.get(prefix), row.fact_name))
    return tax_ids


class SupplierQueryService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager

    def list_suppliers(self, limit: int = 50, offset: int = 0, search: str | None = None) -> list[SupplierListItem]:
        with self._session_manager.session() as session:
            query = select(Supplier).order_by(func.coalesce(Supplier.name, "").asc(), Supplier.tax_id.asc()).offset(offset).limit(limit)
            if search:
                needle = f"%{search.strip().upper()}%"
                query = (
                    select(Supplier)
                    .where(or_(func.upper(Supplier.tax_id).like(needle), func.upper(func.coalesce(Supplier.name, "")).like(needle)))
                    .order_by(func.coalesce(Supplier.name, "").asc(), Supplier.tax_id.asc())
                    .offset(offset)
                    .limit(limit)
                )
            suppliers = session.scalars(query).all()
            tax_ids = [item.tax_id for item in suppliers]
            stats = self._supplier_relation_stats(session, tax_ids)

        items = []
        for supplier in suppliers:
            current = stats.get(supplier.tax_id, {})
            items.append(
                SupplierListItem(
                    tax_id=supplier.tax_id,
                    name=supplier.name,
                    normalized_name=supplier.normalized_name,
                    rupe_status=supplier.rupe_status,
                    dgi_cert_status=supplier.dgi_cert_status,
                    tender_count=current.get("tender_count", 0),
                    award_count=current.get("award_count", 0),
                    last_activity_at=supplier.last_activity_at or current.get("last_activity_at"),
                )
            )
        return items

    def get_supplier(self, tax_id: str) -> SupplierDetailResponse:
        normalized_tax_id = "".join(ch for ch in tax_id if ch.isdigit())
        with self._session_manager.session() as session:
            supplier = session.scalar(select(Supplier).where(Supplier.tax_id == normalized_tax_id))
            if supplier is None:
                raise LookupError("supplier not found")
            stats = self._supplier_relation_stats(session, [supplier.tax_id]).get(supplier.tax_id, {})
            evidence = self._supplier_evidence(session, supplier)
            return SupplierDetailResponse(
                tax_id=supplier.tax_id,
                name=supplier.name,
                normalized_name=supplier.normalized_name,
                rupe_status=supplier.rupe_status,
                rupe_country=supplier.rupe_country,
                rupe_address=supplier.rupe_address,
                rupe_locality=supplier.rupe_locality,
                rupe_department=supplier.rupe_department,
                rupe_updated_at=supplier.rupe_updated_at,
                dgi_cert_status=supplier.dgi_cert_status,
                dgi_cert_issue_date=supplier.dgi_cert_issue_date,
                dgi_cert_expiry_date=supplier.dgi_cert_expiry_date,
                dgi_denomination=supplier.dgi_denomination,
                dgi_fiscal_address=supplier.dgi_fiscal_address,
                dgi_checked_at=supplier.dgi_checked_at,
                dgi_status_note=self._dgi_status_note(supplier.dgi_cert_status),
                tender_count=stats.get("tender_count", 0),
                award_count=stats.get("award_count", 0),
                last_activity_at=supplier.last_activity_at or stats.get("last_activity_at"),
                frequent_organizations=[
                    SupplierFrequentItem(value=value, count=count) for value, count in stats.get("frequent_organizations", [])[:5]
                ],
                frequent_categories=[
                    SupplierFrequentItem(value=value, count=count) for value, count in stats.get("frequent_categories", [])[:5]
                ],
                evidence=evidence,
            )

    def list_supplier_awards(self, tax_id: str) -> list[SupplierAwardItem]:
        normalized_tax_id = "".join(ch for ch in tax_id if ch.isdigit())
        with self._session_manager.session() as session:
            rows = session.execute(
                select(
                    Tender.id,
                    Tender.external_id,
                    Tender.title,
                    Tender.published_at,
                    Tender.closing_at,
                    ExtractedFact.fact_name,
                )
                .join(Document, Document.tender_id == Tender.id)
                .join(ExtractedFact, ExtractedFact.document_id == Document.id)
                .where(ExtractedFact.fact_name.in_(SUPPLIER_TAX_FACTS), ExtractedFact.fact_value == normalized_tax_id)
                .order_by(desc(Tender.published_at), desc(Tender.created_at))
            ).all()
            enrichment = collect_tender_enrichment_map(session, [row.id for row in rows])
            items = []
            for row in rows:
                current = enrichment.get(row.id, {})
                items.append(
                    SupplierAwardItem(
                        tender_id=str(row.id),
                        tender_external_id=row.external_id,
                        tender_title=row.title,
                        relation_type="award" if row.fact_name.startswith("award_") else "supplier",
                        organization_name=current.get("organization_name"),
                        published_at=row.published_at,
                        closing_at=row.closing_at,
                        amount_reference=current.get("amount_reference"),
                        amount_currency=current.get("amount_currency"),
                        amount_uyu=current.get("amount_uyu"),
                        amount_uyu_rate_date=current.get("amount_uyu_rate_date"),
                    )
                )
            return items

    def _supplier_evidence(self, session, supplier: Supplier) -> list[SupplierEvidenceItem]:
        evidence: list[SupplierEvidenceItem] = []
        if supplier.rupe_updated_at:
            evidence.append(
                SupplierEvidenceItem(
                    source_type="rupe",
                    label="Snapshot RUPE vigente",
                    checked_at=supplier.rupe_updated_at,
                    source_url=supplier.rupe_metadata_json.get("resource_url"),
                    detail=supplier.rupe_metadata_json.get("resource_name"),
                )
            )
        latest_dgi = session.scalar(
            select(DgiCertificateCheck)
            .where(DgiCertificateCheck.tax_id == supplier.tax_id)
            .order_by(DgiCertificateCheck.checked_at.desc())
            .limit(1)
        )
        if latest_dgi is not None:
            evidence.append(
                SupplierEvidenceItem(
                    source_type="dgi",
                    label="Ultima consulta DGI",
                    checked_at=latest_dgi.checked_at,
                    source_url=latest_dgi.source_url,
                    detail=latest_dgi.error_detail or latest_dgi.status,
                )
            )
        return evidence

    def _dgi_status_note(self, status: str | None) -> str | None:
        if not status:
            return None
        notes = {
            "valid": "Consulta DGI valida y utilizable.",
            "official_service_fault": "El servicio oficial DGI respondio fault SOAP; estado degradado y no utilizable como senal positiva.",
            "integration_blocked_signature_required": "El endpoint oficial DGI exige capacidades no disponibles en esta integracion actual.",
            "lookup_failed": "La consulta DGI fallo y quedo auditada; no se usa como senal positiva.",
            "response_unclassified": "La respuesta DGI no pudo clasificarse con certeza; queda solo como evidencia auditada.",
        }
        return notes.get(status, f"Estado DGI {status} sin clasificacion adicional.")

    def _supplier_relation_stats(self, session, tax_ids: list[str]) -> dict[str, dict]:
        if not tax_ids:
            return {}
        rows = session.execute(
            select(
                ExtractedFact.fact_value,
                Tender.id,
                Tender.published_at,
                Tender.closing_at,
                Tender.procurement_method,
                ExtractedFact.fact_name,
                ExtractedFact.fact_value_text,
            )
            .join(Document, Document.id == ExtractedFact.document_id)
            .join(Tender, Tender.id == Document.tender_id)
            .where(ExtractedFact.fact_name.in_(SUPPLIER_TAX_FACTS), ExtractedFact.fact_value.in_(tax_ids))
        ).all()
        organizations = session.execute(
            select(
                ExtractedFact.fact_value,
                Tender.id,
                ExtractedFact.fact_value_text,
            )
            .join(Document, Document.id == ExtractedFact.document_id)
            .join(Tender, Tender.id == Document.tender_id)
            .where(ExtractedFact.fact_name == "organismo", Tender.id.in_([row.id for row in rows]))
        ).all() if rows else []
        org_by_tender = {row.id: row.fact_value_text for row in organizations}
        stats: dict[str, dict] = {}
        tender_ids_seen: dict[str, set[uuid.UUID]] = defaultdict(set)
        award_ids_seen: dict[str, set[uuid.UUID]] = defaultdict(set)
        org_counter: dict[str, Counter] = defaultdict(Counter)
        category_counter: dict[str, Counter] = defaultdict(Counter)
        last_activity: dict[str, datetime | None] = {}
        for row in rows:
            tender_ids_seen[row.fact_value].add(row.id)
            if row.fact_name.startswith("award_"):
                award_ids_seen[row.fact_value].add(row.id)
            if org_by_tender.get(row.id):
                org_counter[row.fact_value][org_by_tender[row.id]] += 1
            if row.procurement_method:
                category_counter[row.fact_value][row.procurement_method] += 1
            current_date = (row.closing_at or row.published_at)
            if current_date and (last_activity.get(row.fact_value) is None or current_date > last_activity[row.fact_value]):
                last_activity[row.fact_value] = current_date
        for tax_id in tax_ids:
            stats[tax_id] = {
                "tender_count": len(tender_ids_seen[tax_id]),
                "award_count": len(award_ids_seen[tax_id]),
                "frequent_organizations": org_counter[tax_id].most_common(5),
                "frequent_categories": category_counter[tax_id].most_common(5),
                "last_activity_at": last_activity.get(tax_id),
            }
        return stats


def collect_tender_enrichment_map(session, tender_ids: list[uuid.UUID]) -> dict[uuid.UUID, dict]:
    if not tender_ids:
        return {}
    rows = session.execute(
        select(
            Tender.id,
            Tender.published_at,
            Tender.closing_at,
            ExtractedFact.fact_name,
            ExtractedFact.fact_value,
            ExtractedFact.fact_value_text,
            ExtractedFact.fact_value_num,
            ExtractedFact.unit,
        )
        .join(Document, Document.tender_id == Tender.id)
        .join(ExtractedFact, ExtractedFact.document_id == Document.id)
        .where(
            Tender.id.in_(tender_ids),
            ExtractedFact.fact_name.in_(("organismo", *SUPPLIER_TAX_FACTS, *SUPPLIER_NAME_FACTS, "amount_reference")),
        )
        .order_by(Tender.id.asc(), ExtractedFact.created_at.asc())
    ).all()
    suppliers_by_tax_id = {
        item.tax_id: item
        for item in session.scalars(select(Supplier).where(Supplier.tax_id.in_([row.fact_value for row in rows if row.fact_name in SUPPLIER_TAX_FACTS]))).all()
    } if rows else {}
    items: dict[uuid.UUID, dict] = {}
    grouped: dict[uuid.UUID, list] = defaultdict(list)
    for row in rows:
        grouped[row.id].append(row)
    for tender_id, current_rows in grouped.items():
        amount_reference, amount_currency = amount_fact_for_rows(current_rows)
        reference_date = None
        for row in current_rows:
            if row.published_at or row.closing_at:
                reference_date = (row.published_at or row.closing_at).date()
                break
        amount_uyu, amount_rate_date, conversion_status, conversion_note = convert_amount(session, amount_reference, amount_currency, reference_date)
        suppliers = []
        for tax_id, fact_name_name, source_fact in supplier_pairs_for_rows(current_rows):
            supplier = suppliers_by_tax_id.get(tax_id)
            suppliers.append(
                {
                    "tax_id": tax_id,
                    "name": supplier.name if supplier else fact_name_name,
                    "normalized_name": supplier.normalized_name if supplier else normalize_name(fact_name_name),
                    "rupe_status": supplier.rupe_status if supplier else None,
                    "dgi_cert_status": supplier.dgi_cert_status if supplier else None,
                    "source_fact": source_fact,
                }
            )
        organization_name = organization_name_for_rows(current_rows)
        tcr_signals = match_tcr_signals(session, organization_name)
        items[tender_id] = {
            "organization_name": organization_name,
            "suppliers": suppliers,
            "amount_reference": amount_reference,
            "amount_currency": amount_currency,
            "amount_uyu": amount_uyu,
            "amount_uyu_rate_date": amount_rate_date,
            "amount_conversion_status": conversion_status,
            "amount_conversion_note": conversion_note,
            "tcr_signals": tcr_signals,
        }
    return items


def convert_amount(session, amount_reference: float | None, amount_currency: str | None, reference_date: date | None) -> tuple[float | None, date | None, str, str | None]:
    if amount_reference is None or amount_currency is None:
        return None, None, "missing_amount", "Sin monto o moneda estructurada."
    if amount_currency == "UYU":
        return amount_reference, reference_date, "already_uyu", None
    if amount_currency in {"UI", "UR"}:
        return None, None, "unsupported_currency", f"Moneda {amount_currency} aun no convertida."
    if reference_date is None:
        return None, None, "missing_reference_date", "No hay fecha para elegir cotizacion BCU."
    rate = session.scalar(
        select(FxRate)
        .where(FxRate.rate_date == reference_date, FxRate.currency_code == amount_currency, FxRate.rate_kind == "closing")
        .limit(1)
    )
    if rate is None:
        return None, None, "missing_fx_rate", f"Sin cotizacion BCU para {amount_currency} en {reference_date.isoformat()}."
    return round(amount_reference * rate.rate_to_uyu, 2), rate.rate_date, "converted", None


def match_tcr_signals(session, organization_name: str | None, limit: int = 5) -> list[dict]:
    normalized = normalize_name(organization_name)
    if not normalized:
        return []
    token = normalized[:24]
    rows = session.scalars(
        select(TcrResolution)
        .where(TcrResolution.organization_normalized.like(f"%{token}%"))
        .order_by(TcrResolution.resolution_date.desc().nullslast(), TcrResolution.created_at.desc())
        .limit(limit)
    ).all()
    signals = []
    for row in rows:
        signals.append(
            {
                "resolution_id": row.external_id,
                "resolution_date": row.resolution_date.isoformat() if row.resolution_date else None,
                "title": row.title,
                "organization_name": row.organization_name,
                "topic": row.topic,
                "summary": row.summary,
                "source_url": row.source_url,
                "pdf_url": row.pdf_url,
                "match_basis": "organization_name_heuristic",
            }
        )
    return signals


def get_tender_enrichment(session_manager, tender_id_or_external_id: str) -> TenderEnrichmentResponse:
    with session_manager.session() as session:
        tender = _get_tender(session, tender_id_or_external_id)
        payload = collect_tender_enrichment_map(session, [tender.id]).get(
            tender.id,
            {
                "organization_name": None,
                "suppliers": [],
                "amount_reference": None,
                "amount_currency": None,
                "amount_uyu": None,
                "amount_uyu_rate_date": None,
                "amount_conversion_status": "missing_amount",
                "amount_conversion_note": "Sin monto o moneda estructurada.",
                "tcr_signals": [],
            },
        )
        return TenderEnrichmentResponse(
            tender_id=tender.id,
            organization_name=payload["organization_name"],
            amount_reference=payload["amount_reference"],
            amount_currency=payload["amount_currency"],
            amount_uyu=payload["amount_uyu"],
            amount_uyu_rate_date=payload["amount_uyu_rate_date"].isoformat() if payload["amount_uyu_rate_date"] else None,
            amount_conversion_status=payload["amount_conversion_status"],
            amount_conversion_note=payload["amount_conversion_note"],
            suppliers=[TenderSupplierSummary(**item) for item in payload["suppliers"]],
            tcr_signals=[TenderTcrSignalItem(**item) for item in payload["tcr_signals"]],
        )


def _get_tender(session, tender_id_or_external_id: str) -> Tender:
    tender = None
    try:
        tender_uuid = uuid.UUID(tender_id_or_external_id)
    except ValueError:
        tender_uuid = None
    if tender_uuid is not None:
        tender = session.scalar(select(Tender).where(Tender.id == tender_uuid))
    if tender is None:
        tender = session.scalar(select(Tender).where(Tender.external_id == tender_id_or_external_id))
    if tender is None:
        raise LookupError("tender not found")
    return tender
