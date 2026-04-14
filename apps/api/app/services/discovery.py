from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import uuid
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from sqlalchemy import func, select, update

from app.schemas.discovery import (
    DatasetCatalogItem,
    DatasetCatalogResponse,
    DatasetResourceSummary,
    DiscoveryActionResponse,
    DownloadDecisionSummary,
    DownloadExecutionResponse,
    DownloadHistoryItem,
    DownloadHistoryResponse,
    DownloadQueueItem,
    DownloadQueueResponse,
    IngestionSourceItem,
    IngestionSourcesResponse,
    ResourcePriorityScoreSummary,
)
from procurement_db.models import (
    DatasetCatalog,
    DatasetResource,
    DownloadDecision,
    DownloadRun,
    IngestionRun,
    ResourcePriorityScore,
    SourceSystem,
)
from procurement_utils.settings import get_settings
from procurement_utils.document_targeting import classify_document_targeting


DISCOVERY_POLICY_NAME = "governance_lite_v1"
DOWNLOAD_QUEUE_ELIGIBLE_DECISIONS = {"download_now"}
DOWNLOAD_QUEUE_DEFERRED_DECISIONS = {"priorizable_large", "sample_only"}
DOWNLOAD_QUEUE_BLOCKED_DECISIONS = {"hold_metadata", "skip"}
DOWNLOAD_RUN_TERMINAL_STATUSES = {"completed", "failed", "partial", "blocked", "deferred"}
DISCOVERY_SCORE_WEIGHTS = {
    "vertical_relevance": 0.25,
    "source_quality": 0.20,
    "freshness": 0.15,
    "joinability": 0.15,
    "structural_richness": 0.15,
    "size_efficiency": 0.10,
}


@dataclass(slots=True)
class SeedResourceDefinition:
    resource_key: str
    name: str
    resource_url: str
    format_hint: str | None
    metadata: dict


@dataclass(slots=True)
class SeedDatasetDefinition:
    source_system_code: str
    source_system_name: str
    source_base_url: str
    dataset_key: str
    country_code: str
    vertical_code: str
    candidate_vertical: str
    owner_name: str
    title: str
    description: str
    homepage_url: str
    access_mode: str
    metadata: dict
    resources: list[SeedResourceDefinition]


@dataclass(slots=True)
class GovernedResourceDecision:
    resource_id: str
    resource_key: str
    decision: str
    decision_reason: str
    total_score: float | None
    size_mb: float | None
    effective_format: str


def _now() -> datetime:
    return datetime.now(UTC)


def _round_float(value: float) -> float:
    return float(Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _mb(total_bytes: int | None) -> float | None:
    if total_bytes is None:
        return None
    return _round_float(total_bytes / (1024 * 1024))


def _effective_size_mb(resource: DatasetResource) -> float | None:
    declared_size_mb = resource.metadata_json.get("declared_size_mb") if resource.metadata_json else None
    measured_size_mb = _mb(resource.size_bytes)
    if declared_size_mb is None:
        return measured_size_mb
    try:
        declared = float(declared_size_mb)
    except (TypeError, ValueError):
        return measured_size_mb
    if measured_size_mb is None:
        return _round_float(declared)
    return _round_float(max(measured_size_mb, declared))


def _effective_format(resource: DatasetResource) -> str:
    if resource.format_hint:
        return resource.format_hint.lower()
    path = urlparse(resource.resource_url).path.lower()
    if "." in path.rsplit("/", 1)[-1]:
        return path.rsplit(".", 1)[-1]
    content_type = (resource.content_type or "").lower()
    if "json" in content_type:
        return "json"
    if "xml" in content_type:
        return "xml"
    if "csv" in content_type:
        return "csv"
    if "zip" in content_type:
        return "zip"
    if "7z" in content_type:
        return "7z"
    if "html" in content_type:
        return "html"
    return "unknown"


def _effective_format_hint_from_name(file_name: str) -> str:
    lower_name = file_name.lower()
    if "." not in lower_name:
        return "unknown"
    return lower_name.rsplit(".", 1)[-1]


def _queue_status_for_decision(decision: str) -> str:
    if decision in DOWNLOAD_QUEUE_ELIGIBLE_DECISIONS:
        return "pending"
    if decision in DOWNLOAD_QUEUE_DEFERRED_DECISIONS:
        return "deferred"
    return "blocked"


def _result_status_to_queue_status(result_status: str, error_summary: str | None = None) -> str:
    if result_status in {"downloaded", "unchanged", "sample_only", "skipped"}:
        return "completed"
    if result_status in {"blocked_by_policy", "rejected"}:
        return "blocked"
    if result_status in {"deferred_large_file"}:
        return "deferred"
    if result_status in {"timeout"}:
        return "partial" if error_summary else "failed"
    if result_status in DOWNLOAD_RUN_TERMINAL_STATUSES:
        return result_status
    return "failed"


def discovery_seed_catalog() -> list[SeedDatasetDefinition]:
    return [
        SeedDatasetDefinition(
            source_system_code="arce_current_calls",
            source_system_name="ARCE current calls",
            source_base_url="https://www.comprasestatales.gub.uy/comprasenlinea/jboss/generarReporte",
            dataset_key="uy.procurement.arce.current_calls",
            country_code="uy",
            vertical_code="procurement_uy",
            candidate_vertical="procurement_uy",
            owner_name="ARCE",
            title="ARCE llamados vigentes",
            description="Reporte vivo de llamados vigentes usado por el pipeline operativo actual.",
            homepage_url="https://www.comprasestatales.gub.uy/consultas/consultasLlamado.do",
            access_mode="api",
            metadata={"implemented": True, "phase": "m6_lite", "update_frequency": "daily"},
            resources=[
                SeedResourceDefinition(
                    resource_key="uy.procurement.arce.current_calls.report",
                    name="Reporte XML de llamados vigentes",
                    resource_url="https://www.comprasestatales.gub.uy/comprasenlinea/jboss/generarReporte",
                    format_hint="xml",
                    metadata={"join_keys": ["id_compra", "num_compra", "anio_compra"], "download_scope": "full"},
                )
            ],
        ),
        SeedDatasetDefinition(
            source_system_code="arce_tender_documents",
            source_system_name="ARCE tender documents",
            source_base_url="https://www.comprasestatales.gub.uy/Pliegos",
            dataset_key="uy.procurement.arce.documents",
            country_code="uy",
            vertical_code="procurement_uy",
            candidate_vertical="procurement_uy",
            owner_name="ARCE",
            title="ARCE documentos de llamados",
            description="Dataset operativo para gobernar descargas documentales por archivo antes de bajar binarios.",
            homepage_url="https://www.comprasestatales.gub.uy/",
            access_mode="generated",
            metadata={"implemented": True, "phase": "m6_1", "update_frequency": "continuous"},
            resources=[],
        ),
        SeedDatasetDefinition(
            source_system_code="arce_ocds_historico",
            source_system_name="ARCE OCDS historico",
            source_base_url="https://www.comprasestatales.gub.uy/datos-abiertos/",
            dataset_key="uy.procurement.arce.ocds_historico",
            country_code="uy",
            vertical_code="procurement_uy",
            candidate_vertical="procurement_uy",
            owner_name="ARCE",
            title="ARCE histórico / OCDS",
            description="Placeholder razonable para el histórico/OCDS; se cataloga aunque el vertical no esté implementado.",
            homepage_url="https://www.comprasestatales.gub.uy/datos-abiertos/",
            access_mode="catalog",
            metadata={"implemented": False, "phase": "m6_lite", "update_frequency": "monthly"},
            resources=[
                SeedResourceDefinition(
                    resource_key="uy.procurement.arce.ocds_historico.catalog",
                    name="Catálogo histórico/OCDS",
                    resource_url="https://www.comprasestatales.gub.uy/datos-abiertos/",
                    format_hint="json",
                    metadata={"download_scope": "hold_metadata", "notes": "pendiente de wrapper dedicado"},
                )
            ],
        ),
        SeedDatasetDefinition(
            source_system_code="rupe_registry",
            source_system_name="RUPE registry",
            source_base_url="https://www.gub.uy/agencia-reguladora-compras-estatales/rupe",
            dataset_key="uy.procurement.rupe.suppliers",
            country_code="uy",
            vertical_code="procurement_uy",
            candidate_vertical="procurement_uy",
            owner_name="RUPE",
            title="RUPE proveedores",
            description="Registro único de proveedores del Estado como fuente de joinabilidad para procurement.",
            homepage_url="https://www.gub.uy/agencia-reguladora-compras-estatales/rupe",
            access_mode="catalog",
            metadata={"implemented": False, "phase": "m6_lite", "update_frequency": "weekly"},
            resources=[
                SeedResourceDefinition(
                    resource_key="uy.procurement.rupe.suppliers.portal",
                    name="Portal RUPE",
                    resource_url="https://www.gub.uy/agencia-reguladora-compras-estatales/rupe",
                    format_hint="html",
                    metadata={"download_scope": "hold_metadata", "join_keys": ["rut", "supplier_name"]},
                )
            ],
        ),
        SeedDatasetDefinition(
            source_system_code="bcu_series",
            source_system_name="BCU series",
            source_base_url="https://www.bcu.gub.uy/Estadisticas-e-Indicadores/Paginas/default.aspx",
            dataset_key="uy.finance.bcu.series",
            country_code="uy",
            vertical_code="finance_uy",
            candidate_vertical="finance_uy",
            owner_name="BCU",
            title="BCU series y cuadros",
            description="Serie de referencia para contexto macro y financiero; todavía fuera del vertical operativo actual.",
            homepage_url="https://www.bcu.gub.uy/Estadisticas-e-Indicadores/Paginas/default.aspx",
            access_mode="catalog",
            metadata={"implemented": False, "phase": "m6_lite", "update_frequency": "monthly"},
            resources=[
                SeedResourceDefinition(
                    resource_key="uy.finance.bcu.series.portal",
                    name="Portal de estadísticas BCU",
                    resource_url="https://www.bcu.gub.uy/Estadisticas-e-Indicadores/Paginas/default.aspx",
                    format_hint="zip",
                    metadata={"download_scope": "sample_only", "declared_size_mb": 320},
                )
            ],
        ),
        SeedDatasetDefinition(
            source_system_code="tcr_publicaciones",
            source_system_name="TCR publicaciones",
            source_base_url="https://www.tcr.gub.uy/",
            dataset_key="uy.procurement.tcr.publicaciones",
            country_code="uy",
            vertical_code="procurement_uy",
            candidate_vertical="procurement_uy",
            owner_name="TCR",
            title="TCR publicaciones y resoluciones",
            description="Fuente candidata de gobernanza y control para compras públicas.",
            homepage_url="https://www.tcr.gub.uy/",
            access_mode="catalog",
            metadata={"implemented": False, "phase": "m6_lite", "update_frequency": "weekly"},
            resources=[
                SeedResourceDefinition(
                    resource_key="uy.procurement.tcr.publicaciones.portal",
                    name="Portal TCR",
                    resource_url="https://www.tcr.gub.uy/",
                    format_hint="html",
                    metadata={"download_scope": "hold_metadata"},
                )
            ],
        ),
        SeedDatasetDefinition(
            source_system_code="msp_open_data",
            source_system_name="MSP open data",
            source_base_url="https://catalogodatos.gub.uy/organization/ministerio-de-salud-publica",
            dataset_key="uy.health.msp.catalog",
            country_code="uy",
            vertical_code="health_uy",
            candidate_vertical="health_uy",
            owner_name="MSP",
            title="MSP catálogo de datos",
            description="Semilla de catálogo para vertical salud; sin implementar pipeline todavía.",
            homepage_url="https://catalogodatos.gub.uy/organization/ministerio-de-salud-publica",
            access_mode="catalog",
            metadata={"implemented": False, "phase": "m6_lite", "update_frequency": "monthly"},
            resources=[
                SeedResourceDefinition(
                    resource_key="uy.health.msp.catalog.portal",
                    name="Catálogo MSP",
                    resource_url="https://catalogodatos.gub.uy/organization/ministerio-de-salud-publica",
                    format_hint="html",
                    metadata={"download_scope": "hold_metadata"},
                )
            ],
        ),
        SeedDatasetDefinition(
            source_system_code="mgap_open_data",
            source_system_name="MGAP open data",
            source_base_url="https://catalogodatos.gub.uy/organization/ministerio-de-ganaderia-agricultura-y-pesca",
            dataset_key="uy.agri.mgap.catalog",
            country_code="uy",
            vertical_code="agri_uy",
            candidate_vertical="agri_uy",
            owner_name="MGAP",
            title="MGAP catálogo de datos",
            description="Semilla de catálogo para vertical agro; sin implementar pipeline todavía.",
            homepage_url="https://catalogodatos.gub.uy/organization/ministerio-de-ganaderia-agricultura-y-pesca",
            access_mode="catalog",
            metadata={"implemented": False, "phase": "m6_lite", "update_frequency": "monthly"},
            resources=[
                SeedResourceDefinition(
                    resource_key="uy.agri.mgap.catalog.portal",
                    name="Catálogo MGAP",
                    resource_url="https://catalogodatos.gub.uy/organization/ministerio-de-ganaderia-agricultura-y-pesca",
                    format_hint="html",
                    metadata={"download_scope": "hold_metadata"},
                )
            ],
        ),
    ]


class DiscoveryGovernanceService:
    def __init__(self, session_manager) -> None:
        self._session_manager = session_manager

    def discover_resources(self) -> DiscoveryActionResponse:
        now = _now()
        datasets_seen = 0
        resources_seen = 0
        resources_changed = 0
        with self._session_manager.session() as session:
            for definition in discovery_seed_catalog():
                datasets_seen += 1
                source_system = session.scalar(select(SourceSystem).where(SourceSystem.code == definition.source_system_code))
                if source_system is None:
                    source_system = SourceSystem(
                        code=definition.source_system_code,
                        name=definition.source_system_name,
                        base_url=definition.source_base_url,
                        active=True,
                    )
                    session.add(source_system)
                    session.flush()

                dataset = session.scalar(select(DatasetCatalog).where(DatasetCatalog.dataset_key == definition.dataset_key))
                dataset_created = False
                if dataset is None:
                    dataset = DatasetCatalog(
                        source_system_id=source_system.id,
                        dataset_key=definition.dataset_key,
                        country_code=definition.country_code,
                        vertical_code=definition.vertical_code,
                        candidate_vertical=definition.candidate_vertical,
                        owner_name=definition.owner_name,
                        title=definition.title,
                        description=definition.description,
                        homepage_url=definition.homepage_url,
                        access_mode=definition.access_mode,
                        active=True,
                        metadata_json=definition.metadata,
                    )
                    session.add(dataset)
                    session.flush()
                    dataset_created = True
                else:
                    dataset.source_system_id = source_system.id
                    dataset.country_code = definition.country_code
                    dataset.vertical_code = definition.vertical_code
                    dataset.candidate_vertical = definition.candidate_vertical
                    dataset.owner_name = definition.owner_name
                    dataset.title = definition.title
                    dataset.description = definition.description
                    dataset.homepage_url = definition.homepage_url
                    dataset.access_mode = definition.access_mode
                    dataset.active = True
                    dataset.metadata_json = definition.metadata
                    dataset.updated_at = now

                if dataset_created:
                    resources_changed += 1

                for resource_definition in definition.resources:
                    resources_seen += 1
                    resource = session.scalar(select(DatasetResource).where(DatasetResource.resource_key == resource_definition.resource_key))
                    if resource is None:
                        resource = DatasetResource(
                            dataset_catalog_id=dataset.id,
                            resource_key=resource_definition.resource_key,
                            name=resource_definition.name,
                            resource_url=resource_definition.resource_url,
                            format_hint=resource_definition.format_hint,
                            discovered_at=now,
                            active=True,
                            metadata_json=resource_definition.metadata,
                        )
                        session.add(resource)
                        resources_changed += 1
                    else:
                        resource.dataset_catalog_id = dataset.id
                        resource.name = resource_definition.name
                        resource.resource_url = resource_definition.resource_url
                        resource.format_hint = resource_definition.format_hint
                        resource.active = True
                        resource.metadata_json = resource_definition.metadata
                        resource.updated_at = now
            session.commit()

        return DiscoveryActionResponse(
            status="ok",
            datasets_seen=datasets_seen,
            resources_seen=resources_seen,
            resources_changed=resources_changed,
        )

    def probe_resources(self, limit: int | None = None) -> DiscoveryActionResponse:
        resources_changed = 0
        with self._session_manager.session() as session:
            query = select(DatasetResource).where(DatasetResource.active.is_(True)).order_by(DatasetResource.resource_key.asc())
            if limit is not None:
                query = query.limit(limit)
            resources = session.scalars(query).all()
            for resource in resources:
                resources_changed += 1
                self._probe_single_resource(resource)
            session.commit()

        return DiscoveryActionResponse(
            status="ok",
            datasets_seen=0,
            resources_seen=len(resources),
            resources_changed=resources_changed,
        )

    def score_resources(self) -> DiscoveryActionResponse:
        resources_changed = 0
        with self._session_manager.session() as session:
            resources = session.scalars(select(DatasetResource).where(DatasetResource.active.is_(True)).order_by(DatasetResource.resource_key.asc())).all()
            datasets = {item.id: item for item in session.scalars(select(DatasetCatalog)).all()}
            for resource in resources:
                dataset = datasets[resource.dataset_catalog_id]
                payload = self._build_score_payload(dataset, resource)
                score = session.scalar(select(ResourcePriorityScore).where(ResourcePriorityScore.resource_id == resource.id))
                if score is None:
                    score = ResourcePriorityScore(resource_id=resource.id, scored_at=_now())
                    session.add(score)
                score.vertical_relevance = payload["vertical_relevance"]
                score.source_quality = payload["source_quality"]
                score.freshness = payload["freshness"]
                score.joinability = payload["joinability"]
                score.structural_richness = payload["structural_richness"]
                score.size_efficiency = payload["size_efficiency"]
                score.total_score = payload["total_score"]
                score.weights_json = DISCOVERY_SCORE_WEIGHTS
                score.rationale = payload["rationale"]
                score.scored_at = _now()
                resources_changed += 1
            session.commit()

        return DiscoveryActionResponse(status="ok", datasets_seen=0, resources_seen=len(resources), resources_changed=resources_changed)

    def decide_downloads(self) -> DiscoveryActionResponse:
        resources_changed = 0
        settings = get_settings()
        with self._session_manager.session() as session:
            resources = session.scalars(select(DatasetResource).where(DatasetResource.active.is_(True)).order_by(DatasetResource.resource_key.asc())).all()
            scores = {item.resource_id: item for item in session.scalars(select(ResourcePriorityScore)).all()}
            for resource in resources:
                score = scores.get(resource.id)
                payload = self._build_decision_payload(
                    resource=resource,
                    score=score,
                    immediate_download_max_mb=settings.discovery_immediate_download_max_mb,
                    large_file_threshold_mb=settings.discovery_large_file_threshold_mb,
                    sample_only_threshold_mb=settings.discovery_sample_only_threshold_mb,
                )
                decision = session.scalar(select(DownloadDecision).where(DownloadDecision.resource_id == resource.id))
                if decision is None:
                    decision = DownloadDecision(resource_id=resource.id, decided_at=_now(), decision="hold_metadata", decision_reason="")
                    session.add(decision)
                decision.decision = payload["decision"]
                decision.decision_reason = payload["decision_reason"]
                decision.policy_name = DISCOVERY_POLICY_NAME
                decision.decided_at = _now()
                decision.metadata_json = payload["metadata_json"]
                self._sync_decision_queue_state(decision=decision, resource=resource, decision_metadata=payload["metadata_json"])
                resources_changed += 1
            session.commit()

        return DiscoveryActionResponse(status="ok", datasets_seen=0, resources_seen=len(resources), resources_changed=resources_changed)

    def recalculate_scores(self) -> DiscoveryActionResponse:
        self.discover_resources()
        self.score_resources()
        return self.decide_downloads()

    def ensure_procurement_document_governance(
        self,
        *,
        tender_external_id: str,
        source_record_id: str,
        document_type: str,
        file_name: str,
        source_title: str | None = None,
        source_label: str | None = None,
        source_link_text: str | None = None,
        source_link_context: str | None = None,
        source_url: str,
        storage_path: str,
        probe_content_type: str | None = None,
        probe_size_bytes: int | None = None,
        probe_etag: str | None = None,
        probe_last_modified: str | None = None,
        probe_status: str = "completed",
        probe_error: str | None = None,
    ) -> GovernedResourceDecision:
        now = _now()
        settings = get_settings()
        with self._session_manager.session() as session:
            source_system = session.scalar(select(SourceSystem).where(SourceSystem.code == "arce_tender_documents"))
            if source_system is None:
                source_system = SourceSystem(
                    code="arce_tender_documents",
                    name="ARCE tender documents",
                    base_url="https://www.comprasestatales.gub.uy/Pliegos",
                    active=True,
                )
                session.add(source_system)
                session.flush()

            dataset = session.scalar(select(DatasetCatalog).where(DatasetCatalog.dataset_key == "uy.procurement.arce.documents"))
            if dataset is None:
                dataset = DatasetCatalog(
                    source_system_id=source_system.id,
                    dataset_key="uy.procurement.arce.documents",
                    country_code="uy",
                    vertical_code="procurement_uy",
                    candidate_vertical="procurement_uy",
                    owner_name="ARCE",
                    title="ARCE documentos de llamados",
                    description="Dataset operativo para gobernar descargas documentales por archivo antes de bajar binarios.",
                    homepage_url="https://www.comprasestatales.gub.uy/",
                    access_mode="generated",
                    active=True,
                    metadata_json={"implemented": True, "phase": "m6_1", "update_frequency": "continuous"},
                )
                session.add(dataset)
                session.flush()

            resource_key = f"uy.procurement.arce.documents::{source_record_id}::{file_name.lower()}"
            resource = session.scalar(select(DatasetResource).where(DatasetResource.resource_key == resource_key))
            if resource is None:
                resource = DatasetResource(
                    dataset_catalog_id=dataset.id,
                    resource_key=resource_key,
                    name=file_name,
                    resource_url=source_url,
                    format_hint=_effective_format_hint_from_name(file_name),
                    discovered_at=now,
                    active=True,
                    metadata_json={},
                )
                session.add(resource)
                session.flush()

            resource.name = file_name
            resource.resource_url = source_url
            resource.format_hint = _effective_format_hint_from_name(file_name)
            resource.content_type = probe_content_type or resource.content_type
            resource.size_bytes = probe_size_bytes if probe_size_bytes is not None else resource.size_bytes
            resource.etag = probe_etag
            resource.last_modified = probe_last_modified
            resource.probe_status = probe_status
            resource.availability_status = "reachable" if probe_status == "completed" else "unknown"
            resource.probe_error = probe_error
            resource.probed_at = now
            resource.active = True
            resource.metadata_json = {
                **(resource.metadata_json or {}),
                "tender_external_id": tender_external_id,
                "source_record_id": source_record_id,
                "document_type": document_type,
                "title": source_title,
                "source_label": source_label,
                "source_link_text": source_link_text,
                "source_link_context": source_link_context,
                "storage_path": storage_path,
            }
            targeting = classify_document_targeting(
                document_type=document_type,
                file_name=file_name,
                title=source_title,
                source_label=source_label,
                link_text=source_link_text,
                link_context=source_link_context,
                effective_format=resource.format_hint,
            )
            resource.metadata_json = {
                **resource.metadata_json,
                "adjudication_candidate": targeting.adjudication_candidate,
                "adjudication_hint": targeting.adjudication_hint,
                "resolution_classification": targeting.resolution_classification,
                "resolution_reason": targeting.resolution_reason,
                "supplier_evidence_candidate": targeting.supplier_evidence_candidate,
                "supplier_evidence_hint": targeting.supplier_evidence_hint,
                "low_value_document": targeting.low_value_document,
                "low_value_reason": targeting.low_value_reason,
                "targeting_label": targeting.targeting_label,
            }

            payload = self._build_score_payload(dataset, resource)
            score = session.scalar(select(ResourcePriorityScore).where(ResourcePriorityScore.resource_id == resource.id))
            if score is None:
                score = ResourcePriorityScore(resource_id=resource.id, scored_at=now)
                session.add(score)
            score.vertical_relevance = payload["vertical_relevance"]
            score.source_quality = payload["source_quality"]
            score.freshness = payload["freshness"]
            score.joinability = payload["joinability"]
            score.structural_richness = payload["structural_richness"]
            score.size_efficiency = payload["size_efficiency"]
            score.total_score = payload["total_score"]
            score.weights_json = DISCOVERY_SCORE_WEIGHTS
            score.rationale = payload["rationale"]
            score.scored_at = now

            decision_payload = self._build_decision_payload(
                resource=resource,
                score=score,
                immediate_download_max_mb=settings.discovery_immediate_download_max_mb,
                large_file_threshold_mb=settings.discovery_large_file_threshold_mb,
                sample_only_threshold_mb=settings.discovery_sample_only_threshold_mb,
            )
            effective_format = decision_payload["metadata_json"].get("effective_format", _effective_format(resource))
            size_mb = decision_payload["metadata_json"].get("size_mb")
            if (
                probe_status == "completed"
                and effective_format in {"pdf", "doc", "docx", "xls", "xlsx", "odt", "ods", "rtf"}
                and (size_mb is None or size_mb <= settings.discovery_immediate_download_max_mb)
            ):
                decision_payload["decision"] = "download_now"
                decision_payload["decision_reason"] = "documento operativo de procurement con tamano apto para descarga inmediata"
                decision_payload["run_status"] = "planned"
            decision = session.scalar(select(DownloadDecision).where(DownloadDecision.resource_id == resource.id))
            if decision is None:
                decision = DownloadDecision(resource_id=resource.id, decided_at=now, decision="hold_metadata", decision_reason="")
                session.add(decision)
            decision.decision = decision_payload["decision"]
            decision.decision_reason = decision_payload["decision_reason"]
            decision.policy_name = DISCOVERY_POLICY_NAME
            decision.decided_at = now
            decision.metadata_json = {
                **decision_payload["metadata_json"],
                "tender_external_id": tender_external_id,
                "source_record_id": source_record_id,
            }
            self._sync_decision_queue_state(decision=decision, resource=resource, decision_metadata=decision.metadata_json)
            session.commit()

            return GovernedResourceDecision(
                resource_id=str(resource.id),
                resource_key=resource.resource_key,
                decision=decision.decision,
                decision_reason=decision.decision_reason,
                total_score=float(score.total_score),
                size_mb=decision.metadata_json.get("size_mb"),
                effective_format=decision.metadata_json.get("effective_format", _effective_format(resource)),
            )

    def record_download_execution(
        self,
        *,
        resource_id: str,
        status: str,
        decision_snapshot: str | None,
        bytes_downloaded: int,
        error_summary: str | None,
        metadata_json: dict,
    ) -> None:
        now = _now()
        started_at = metadata_json.get("started_at", now)
        if isinstance(started_at, str):
            started_at = datetime.fromisoformat(started_at)
        with self._session_manager.session() as session:
            resource_uuid = uuid.UUID(resource_id)
            decision = session.scalar(select(DownloadDecision).where(DownloadDecision.resource_id == resource_uuid))
            queue_status = _result_status_to_queue_status(status, error_summary)
            run = DownloadRun(
                resource_id=resource_uuid,
                decision_id=decision.id if decision else None,
                status=queue_status,
                result_status=status,
                decision_snapshot=decision_snapshot,
                bytes_downloaded=bytes_downloaded,
                error_summary=error_summary,
                metadata_json=metadata_json,
                started_at=started_at,
                finished_at=now,
            )
            session.add(run)
            session.flush()
            if decision is not None:
                decision.claimed_at = None
                decision.claimed_by = None
                decision.last_run_id = run.id
                decision.last_run_at = now
                decision.last_run_status = queue_status
                decision.queue_status = queue_status
                decision.queue_status_updated_at = now
            session.commit()

    def get_catalog(self) -> DatasetCatalogResponse:
        with self._session_manager.session() as session:
            datasets = session.scalars(select(DatasetCatalog).order_by(DatasetCatalog.candidate_vertical.asc(), DatasetCatalog.dataset_key.asc())).all()
            source_systems = {item.id: item for item in session.scalars(select(SourceSystem)).all()}
            resources = session.scalars(select(DatasetResource).order_by(DatasetResource.resource_key.asc())).all()
            scores = {item.resource_id: item for item in session.scalars(select(ResourcePriorityScore)).all()}
            decisions = {item.resource_id: item for item in session.scalars(select(DownloadDecision)).all()}

        resources_by_dataset: dict = {}
        for resource in resources:
            resources_by_dataset.setdefault(resource.dataset_catalog_id, []).append(resource)

        items = [
            self._dataset_to_schema(
                dataset=dataset,
                source_system=source_systems.get(dataset.source_system_id),
                resources=resources_by_dataset.get(dataset.id, []),
                scores=scores,
                decisions=decisions,
            )
            for dataset in datasets
        ]
        return DatasetCatalogResponse(items=items)

    def get_catalog_item(self, dataset_id: str) -> DatasetCatalogItem:
        payload = self.get_catalog()
        for item in payload.items:
            if str(item.id) == dataset_id or item.dataset_key == dataset_id:
                return item
        raise LookupError(f"Dataset {dataset_id} no existe")

    def get_download_queue(self) -> DownloadQueueResponse:
        with self._session_manager.session() as session:
            items = self._build_download_queue_items(session)
        items.sort(
            key=lambda item: (
                1 if item.queue_status == "running" else 0,
                1 if item.queue_status == "pending" else 0,
                item.total_score or 0,
                item.decided_at,
            ),
            reverse=True,
        )
        return DownloadQueueResponse(items=items)

    def get_download_rejected(self) -> DownloadQueueResponse:
        with self._session_manager.session() as session:
            items = [
                item
                for item in self._build_download_queue_items(session)
                if item.queue_status in {"blocked", "deferred"} or item.decision in DOWNLOAD_QUEUE_BLOCKED_DECISIONS
            ]
        items.sort(key=lambda item: item.decided_at, reverse=True)
        return DownloadQueueResponse(items=items)

    def get_download_history(self, limit: int = 50) -> DownloadHistoryResponse:
        with self._session_manager.session() as session:
            runs = session.scalars(select(DownloadRun).order_by(DownloadRun.started_at.desc()).limit(limit)).all()
            resources = {item.id: item for item in session.scalars(select(DatasetResource)).all()}
            datasets = {item.id: item for item in session.scalars(select(DatasetCatalog)).all()}

        items = []
        for run in runs:
            resource = resources.get(run.resource_id)
            if resource is None:
                continue
            dataset = datasets.get(resource.dataset_catalog_id)
            if dataset is None:
                continue
            items.append(
                DownloadHistoryItem(
                    run_id=run.id,
                    decision_id=run.decision_id,
                    resource_id=resource.id,
                    dataset_key=dataset.dataset_key,
                    dataset_title=dataset.title,
                    resource_name=resource.name,
                    status=run.status,
                    result_status=run.result_status,
                    decision_snapshot=run.decision_snapshot,
                    worker_name=run.worker_name,
                    bytes_downloaded=run.bytes_downloaded,
                    bytes_downloaded_mb=_mb(run.bytes_downloaded) or 0.0,
                    error_summary=run.error_summary,
                    started_at=run.started_at,
                    finished_at=run.finished_at,
                    metadata_json=run.metadata_json,
                )
            )
        return DownloadHistoryResponse(items=items)

    def get_download_runs(self, limit: int = 50) -> DownloadHistoryResponse:
        return self.get_download_history(limit=limit)

    def claim_download_queue(self, *, worker_name: str, limit: int = 10) -> list[DownloadRun]:
        claimed_runs: list[DownloadRun] = []
        allowed_statuses = {"pending", "failed", "partial"}
        with self._session_manager.session() as session:
            candidate_ids = session.scalars(
                select(DownloadDecision.id)
                .join(DatasetResource, DatasetResource.id == DownloadDecision.resource_id)
                .where(
                    DatasetResource.active.is_(True),
                    DownloadDecision.decision.in_(DOWNLOAD_QUEUE_ELIGIBLE_DECISIONS),
                    DownloadDecision.queue_status.in_(allowed_statuses),
                )
                .order_by(DownloadDecision.decided_at.asc())
                .limit(limit * 5)
            ).all()

            for decision_id in candidate_ids:
                now = _now()
                updated = session.execute(
                    update(DownloadDecision)
                    .where(
                        DownloadDecision.id == decision_id,
                        DownloadDecision.decision.in_(DOWNLOAD_QUEUE_ELIGIBLE_DECISIONS),
                        DownloadDecision.queue_status.in_(allowed_statuses),
                    )
                    .values(
                        queue_status="running",
                        queue_status_updated_at=now,
                        claimed_at=now,
                        claimed_by=worker_name,
                        last_run_status="running",
                    )
                )
                if updated.rowcount != 1:
                    continue

                decision = session.scalar(select(DownloadDecision).where(DownloadDecision.id == decision_id))
                if decision is None:
                    session.rollback()
                    continue
                run = DownloadRun(
                    resource_id=decision.resource_id,
                    decision_id=decision.id,
                    status="running",
                    result_status=None,
                    decision_snapshot=decision.decision,
                    worker_name=worker_name,
                    bytes_downloaded=0,
                    error_summary=None,
                    metadata_json={
                        "execution_fingerprint": decision.execution_fingerprint,
                        "claimed_from_queue_status": "pending",
                    },
                    started_at=now,
                    finished_at=None,
                )
                session.add(run)
                session.flush()
                decision.last_run_id = run.id
                decision.last_run_at = now
                session.commit()
                claimed_runs.append(run)
                if len(claimed_runs) >= limit:
                    break
        return claimed_runs

    def finalize_download_run(
        self,
        *,
        run_id: str,
        status: str,
        result_status: str | None,
        bytes_downloaded: int = 0,
        error_summary: str | None = None,
        metadata_json: dict | None = None,
    ) -> DownloadRun:
        now = _now()
        with self._session_manager.session() as session:
            run = session.scalar(select(DownloadRun).where(DownloadRun.id == uuid.UUID(run_id)))
            if run is None:
                raise LookupError(f"Download run {run_id} no existe")
            run.status = status
            run.result_status = result_status
            run.bytes_downloaded = bytes_downloaded
            run.error_summary = error_summary
            run.finished_at = now
            run.metadata_json = {**(run.metadata_json or {}), **(metadata_json or {})}
            if run.decision_id is not None:
                decision = session.scalar(select(DownloadDecision).where(DownloadDecision.id == run.decision_id))
                if decision is not None:
                    decision.queue_status = status
                    decision.queue_status_updated_at = now
                    decision.claimed_at = None
                    decision.claimed_by = None
                    decision.last_run_id = run.id
                    decision.last_run_at = now
                    decision.last_run_status = status
            session.commit()
            session.refresh(run)
            return run

    def retry_download_decision(self, decision_id: str) -> DownloadQueueItem:
        with self._session_manager.session() as session:
            decision = session.scalar(select(DownloadDecision).where(DownloadDecision.id == uuid.UUID(decision_id)))
            if decision is None:
                raise LookupError(f"Download decision {decision_id} no existe")
            if decision.queue_status == "running":
                raise ValueError("No se puede reintentar una decision que esta corriendo")
            decision.queue_status = "pending" if decision.decision in DOWNLOAD_QUEUE_ELIGIBLE_DECISIONS else _queue_status_for_decision(decision.decision)
            decision.queue_status_updated_at = _now()
            decision.claimed_at = None
            decision.claimed_by = None
            metadata_json = dict(decision.metadata_json or {})
            metadata_json["retry_requested_at"] = decision.queue_status_updated_at.isoformat()
            decision.metadata_json = metadata_json
            session.commit()
            return self._build_download_queue_items(session, decision_ids=[decision.id])[0]

    def override_download_decision(self, decision_id: str, *, decision_value: str, reason: str) -> DownloadQueueItem:
        now = _now()
        with self._session_manager.session() as session:
            decision = session.scalar(select(DownloadDecision).where(DownloadDecision.id == uuid.UUID(decision_id)))
            if decision is None:
                raise LookupError(f"Download decision {decision_id} no existe")
            resource = session.scalar(select(DatasetResource).where(DatasetResource.id == decision.resource_id))
            if resource is None:
                raise LookupError(f"Dataset resource para decision {decision_id} no existe")
            metadata_json = dict(decision.metadata_json or {})
            metadata_json["override"] = {"decision": decision_value, "reason": reason, "overridden_at": now.isoformat()}
            decision.decision = decision_value
            decision.decision_reason = reason
            decision.decided_at = now
            decision.metadata_json = metadata_json
            self._sync_decision_queue_state(decision=decision, resource=resource, decision_metadata=metadata_json, force_reset=True)
            session.commit()
            return self._build_download_queue_items(session, decision_ids=[decision.id])[0]

    def get_download_queue_summary(self) -> dict[str, int]:
        queue = self.get_download_queue().items
        return {
            "pending": sum(1 for item in queue if item.queue_status == "pending"),
            "running": sum(1 for item in queue if item.queue_status == "running"),
            "completed": sum(1 for item in queue if item.queue_status == "completed"),
            "failed": sum(1 for item in queue if item.queue_status == "failed"),
            "partial": sum(1 for item in queue if item.queue_status == "partial"),
            "blocked": sum(1 for item in queue if item.queue_status == "blocked"),
            "deferred": sum(1 for item in queue if item.queue_status == "deferred"),
        }

    def get_ingestion_sources(self) -> IngestionSourcesResponse:
        with self._session_manager.session() as session:
            source_systems = session.scalars(select(SourceSystem).order_by(SourceSystem.code.asc())).all()
            dataset_counts = {
                source_system_id: count
                for source_system_id, count in session.execute(
                    select(DatasetCatalog.source_system_id, func.count(DatasetCatalog.id)).group_by(DatasetCatalog.source_system_id)
                ).all()
            }
            resource_counts = {
                source_system_id: count
                for source_system_id, count in session.execute(
                    select(DatasetCatalog.source_system_id, func.count(DatasetResource.id))
                    .join(DatasetResource, DatasetResource.dataset_catalog_id == DatasetCatalog.id)
                    .where(DatasetResource.active.is_(True))
                    .group_by(DatasetCatalog.source_system_id)
                ).all()
            }
            latest_runs = {}
            for run in session.scalars(select(IngestionRun).order_by(IngestionRun.started_at.desc())).all():
                latest_runs.setdefault(run.source_system_id, run)

        return IngestionSourcesResponse(
            items=[
                IngestionSourceItem(
                    source_system_id=source.id,
                    code=source.code,
                    name=source.name,
                    base_url=source.base_url,
                    active=source.active,
                    datasets_total=dataset_counts.get(source.id, 0),
                    active_resources_total=resource_counts.get(source.id, 0),
                    latest_ingestion_started_at=latest_runs.get(source.id).started_at if latest_runs.get(source.id) else None,
                    latest_ingestion_status=latest_runs.get(source.id).status if latest_runs.get(source.id) else None,
                )
                for source in source_systems
            ]
        )

    def _dataset_to_schema(
        self,
        dataset: DatasetCatalog,
        source_system: SourceSystem | None,
        resources: list[DatasetResource],
        scores: dict,
        decisions: dict,
    ) -> DatasetCatalogItem:
        return DatasetCatalogItem(
            id=dataset.id,
            dataset_key=dataset.dataset_key,
            country_code=dataset.country_code,
            vertical_code=dataset.vertical_code,
            candidate_vertical=dataset.candidate_vertical,
            owner_name=dataset.owner_name,
            title=dataset.title,
            description=dataset.description,
            homepage_url=dataset.homepage_url,
            access_mode=dataset.access_mode,
            active=dataset.active,
            metadata_json=dataset.metadata_json,
            source_system_code=source_system.code if source_system else None,
            source_system_name=source_system.name if source_system else None,
            resources=[
                DatasetResourceSummary(
                    id=resource.id,
                    resource_key=resource.resource_key,
                    name=resource.name,
                    resource_url=resource.resource_url,
                    format_hint=resource.format_hint,
                    content_type=resource.content_type,
                    size_bytes=resource.size_bytes,
                    size_mb=_effective_size_mb(resource),
                    etag=resource.etag,
                    last_modified=resource.last_modified,
                    probe_status=resource.probe_status,
                    availability_status=resource.availability_status,
                    probe_error=resource.probe_error,
                    discovered_at=resource.discovered_at,
                    probed_at=resource.probed_at,
                    metadata_json=resource.metadata_json,
                    score=self._score_to_schema(scores.get(resource.id)),
                    decision=self._decision_to_schema(decisions.get(resource.id)),
                )
                for resource in resources
            ],
        )

    def _score_to_schema(self, score: ResourcePriorityScore | None) -> ResourcePriorityScoreSummary | None:
        if score is None:
            return None
        return ResourcePriorityScoreSummary(
            vertical_relevance=float(score.vertical_relevance),
            source_quality=float(score.source_quality),
            freshness=float(score.freshness),
            joinability=float(score.joinability),
            structural_richness=float(score.structural_richness),
            size_efficiency=float(score.size_efficiency),
            total_score=float(score.total_score),
            rationale=score.rationale,
            weights_json=score.weights_json,
            scored_at=score.scored_at,
        )

    def _decision_to_schema(self, decision: DownloadDecision | None) -> DownloadDecisionSummary | None:
        if decision is None:
            return None
        return DownloadDecisionSummary(
            id=decision.id,
            decision=decision.decision,
            decision_reason=decision.decision_reason,
            policy_name=decision.policy_name,
            queue_status=decision.queue_status,
            queue_status_updated_at=decision.queue_status_updated_at,
            execution_fingerprint=decision.execution_fingerprint,
            claimed_at=decision.claimed_at,
            claimed_by=decision.claimed_by,
            last_run_id=decision.last_run_id,
            last_run_at=decision.last_run_at,
            last_run_status=decision.last_run_status,
            decided_at=decision.decided_at,
            metadata_json=decision.metadata_json,
        )

    def _build_download_queue_items(self, session, decision_ids: list[uuid.UUID] | None = None) -> list[DownloadQueueItem]:
        datasets = {item.id: item for item in session.scalars(select(DatasetCatalog)).all()}
        resources = {item.id: item for item in session.scalars(select(DatasetResource)).all()}
        scores = {item.resource_id: item for item in session.scalars(select(ResourcePriorityScore)).all()}
        query = select(DownloadDecision)
        if decision_ids:
            query = query.where(DownloadDecision.id.in_(decision_ids))
        decisions = session.scalars(query).all()
        items: list[DownloadQueueItem] = []
        for decision in decisions:
            resource = resources.get(decision.resource_id)
            if resource is None:
                continue
            dataset = datasets.get(resource.dataset_catalog_id)
            if dataset is None:
                continue
            score = scores.get(resource.id)
            items.append(
                DownloadQueueItem(
                    decision_id=decision.id,
                    resource_id=resource.id,
                    dataset_key=dataset.dataset_key,
                    dataset_title=dataset.title,
                    owner_name=dataset.owner_name,
                    candidate_vertical=dataset.candidate_vertical,
                    resource_name=resource.name,
                    resource_url=resource.resource_url,
                    source_title=(resource.metadata_json or {}).get("title"),
                    source_label=(resource.metadata_json or {}).get("source_label"),
                    format_hint=resource.format_hint,
                    size_bytes=resource.size_bytes,
                    size_mb=_effective_size_mb(resource),
                    total_score=float(score.total_score) if score else None,
                    decision=decision.decision,
                    decision_reason=decision.decision_reason,
                    adjudication_candidate=bool((resource.metadata_json or {}).get("adjudication_candidate")),
                    adjudication_hint=(resource.metadata_json or {}).get("adjudication_hint"),
                    resolution_classification=(resource.metadata_json or {}).get("resolution_classification"),
                    resolution_reason=(resource.metadata_json or {}).get("resolution_reason"),
                    supplier_evidence_candidate=bool((resource.metadata_json or {}).get("supplier_evidence_candidate")),
                    supplier_evidence_hint=(resource.metadata_json or {}).get("supplier_evidence_hint"),
                    low_value_document=bool((resource.metadata_json or {}).get("low_value_document")),
                    low_value_reason=(resource.metadata_json or {}).get("low_value_reason"),
                    queue_status=decision.queue_status,
                    queue_status_updated_at=decision.queue_status_updated_at,
                    claimed_at=decision.claimed_at,
                    claimed_by=decision.claimed_by,
                    execution_fingerprint=decision.execution_fingerprint,
                    last_run_id=decision.last_run_id,
                    last_run_at=decision.last_run_at,
                    last_run_status=decision.last_run_status,
                    decided_at=decision.decided_at,
                )
            )
        return items

    def _sync_decision_queue_state(
        self,
        *,
        decision: DownloadDecision,
        resource: DatasetResource,
        decision_metadata: dict,
        force_reset: bool = False,
    ) -> None:
        now = _now()
        fingerprint = self._build_execution_fingerprint(resource=resource, decision_value=decision.decision, decision_metadata=decision_metadata)
        baseline_status = _queue_status_for_decision(decision.decision)
        previous_fingerprint = decision.execution_fingerprint
        previous_status = decision.queue_status
        decision.execution_fingerprint = fingerprint
        decision.queue_status_updated_at = now
        if force_reset or previous_fingerprint != fingerprint:
            decision.claimed_at = None
            decision.claimed_by = None
            decision.queue_status = baseline_status
            if baseline_status != "running":
                decision.last_run_status = baseline_status
            return
        if previous_status == "running":
            return
        if previous_status == "completed" and baseline_status == "pending":
            decision.queue_status = "completed"
            return
        if previous_status in {"failed", "partial"} and baseline_status == "pending":
            decision.queue_status = previous_status
            return
        decision.queue_status = baseline_status

    def _build_execution_fingerprint(self, *, resource: DatasetResource, decision_value: str, decision_metadata: dict) -> str:
        payload = {
            "decision": decision_value,
            "resource_url": resource.resource_url,
            "etag": resource.etag,
            "last_modified": resource.last_modified,
            "size_bytes": resource.size_bytes,
            "storage_path": resource.metadata_json.get("storage_path") if resource.metadata_json else None,
            "document_type": resource.metadata_json.get("document_type") if resource.metadata_json else None,
            "effective_format": decision_metadata.get("effective_format"),
            "size_mb": decision_metadata.get("size_mb"),
        }
        digest = hashlib.sha256(repr(sorted(payload.items())).encode("utf-8")).hexdigest()
        return digest

    def _probe_single_resource(self, resource: DatasetResource) -> None:
        now = _now()
        headers = {}
        status = "failed"
        availability_status = "unknown"
        error = None
        try:
            request = Request(resource.resource_url, headers={"User-Agent": "procurementuy/0.1"}, method="HEAD")
            with urlopen(request, timeout=20) as response:
                headers = dict(response.headers.items())
                status = "completed"
                availability_status = "reachable" if 200 <= response.status < 400 else "degraded"
        except Exception as exc:
            try:
                request = Request(resource.resource_url, headers={"User-Agent": "procurementuy/0.1"}, method="GET")
                with urlopen(request, timeout=20) as response:
                    headers = dict(response.headers.items())
                    status = "completed"
                    availability_status = "reachable" if 200 <= response.status < 400 else "degraded"
            except Exception as second_exc:
                error = str(second_exc or exc)

        if status == "completed":
            content_length = headers.get("Content-Length")
            resource.size_bytes = int(content_length) if content_length and content_length.isdigit() else resource.size_bytes
            resource.content_type = headers.get("Content-Type", resource.content_type)
            resource.etag = headers.get("ETag")
            resource.last_modified = headers.get("Last-Modified")
            resource.probe_status = status
            resource.availability_status = availability_status
            resource.probe_error = None
            resource.probed_at = now
        else:
            resource.probe_status = "failed"
            resource.availability_status = "unknown"
            resource.probe_error = error
            resource.probed_at = now
        resource.updated_at = now

    def _build_score_payload(self, dataset: DatasetCatalog, resource: DatasetResource) -> dict:
        effective_format = _effective_format(resource)
        size_mb = _effective_size_mb(resource)
        vertical_relevance = 100.0 if dataset.candidate_vertical == "procurement_uy" else 65.0 if dataset.candidate_vertical == dataset.vertical_code else 35.0
        source_quality = 90.0 if dataset.owner_name in {"ARCE", "RUPE", "BCU", "TCR"} else 75.0
        freshness = 95.0 if dataset.metadata_json.get("update_frequency") == "daily" else 75.0 if dataset.metadata_json.get("update_frequency") == "weekly" else 60.0
        if resource.probe_status == "failed":
            freshness = min(freshness, 25.0)
        joinability = 90.0 if effective_format in {"json", "xml", "csv"} else 75.0 if effective_format in {"xls", "xlsx"} else 45.0 if effective_format in {"zip", "7z"} else 30.0
        structural_richness = 90.0 if effective_format in {"json", "xml"} else 80.0 if effective_format in {"csv", "xls", "xlsx"} else 35.0
        if size_mb is None:
            size_efficiency = 55.0 if effective_format not in {"zip", "7z"} else 35.0
        elif size_mb <= 25:
            size_efficiency = 95.0
        elif size_mb <= 100:
            size_efficiency = 75.0
        elif size_mb <= 250:
            size_efficiency = 45.0
        else:
            size_efficiency = 20.0
        total_score = _round_float(
            vertical_relevance * DISCOVERY_SCORE_WEIGHTS["vertical_relevance"]
            + source_quality * DISCOVERY_SCORE_WEIGHTS["source_quality"]
            + freshness * DISCOVERY_SCORE_WEIGHTS["freshness"]
            + joinability * DISCOVERY_SCORE_WEIGHTS["joinability"]
            + structural_richness * DISCOVERY_SCORE_WEIGHTS["structural_richness"]
            + size_efficiency * DISCOVERY_SCORE_WEIGHTS["size_efficiency"]
        )
        return {
            "vertical_relevance": _round_float(vertical_relevance),
            "source_quality": _round_float(source_quality),
            "freshness": _round_float(freshness),
            "joinability": _round_float(joinability),
            "structural_richness": _round_float(structural_richness),
            "size_efficiency": _round_float(size_efficiency),
            "total_score": total_score,
            "rationale": f"format={effective_format} size_mb={size_mb if size_mb is not None else 'unknown'} vertical={dataset.candidate_vertical} freshness={dataset.metadata_json.get('update_frequency')}",
        }

    def _build_decision_payload(
        self,
        resource: DatasetResource,
        score: ResourcePriorityScore | None,
        immediate_download_max_mb: int,
        large_file_threshold_mb: int,
        sample_only_threshold_mb: int,
    ) -> dict:
        effective_format = _effective_format(resource)
        size_mb = _effective_size_mb(resource)
        total_score = float(score.total_score) if score else 0.0

        if effective_format == "7z":
            decision = "sample_only"
            reason = "archivo 7z; diferir descarga completa y evaluar muestra/manualmente"
            run_status = "planned"
        elif effective_format == "zip" and (size_mb is None or size_mb > immediate_download_max_mb):
            decision = "priorizable_large"
            reason = "zip potencialmente pesado; priorizar segun score antes de descargar completo"
            run_status = "planned"
        elif resource.probe_status == "failed":
            decision = "hold_metadata"
            reason = "probe fallido; conservar metadata y reintentar antes de descargar"
            run_status = "deferred"
        elif size_mb is not None and size_mb > sample_only_threshold_mb:
            decision = "sample_only" if total_score >= 60 else "skip"
            reason = "recurso muy pesado para descarga inmediata"
            run_status = "planned" if decision == "sample_only" else "rejected"
        elif size_mb is not None and size_mb > large_file_threshold_mb:
            decision = "priorizable_large" if total_score >= 70 else "hold_metadata"
            reason = "recurso grande; diferir hasta que el vertical lo priorice"
            run_status = "planned" if decision == "priorizable_large" else "deferred"
        elif total_score >= 70 and effective_format in {"json", "xml", "csv"}:
            decision = "download_now"
            reason = "score alto y formato estructurado eficiente para descarga inmediata"
            run_status = "planned"
        elif total_score >= 55:
            decision = "hold_metadata"
            reason = "recurso interesante pero sin justificacion suficiente para descargar ahora"
            run_status = "deferred"
        else:
            decision = "skip"
            reason = "score bajo para el vertical operativo actual"
            run_status = "rejected"

        return {
            "decision": decision,
            "decision_reason": reason,
            "run_status": run_status,
            "metadata_json": {
                "effective_format": effective_format,
                "size_mb": size_mb,
                "total_score": _round_float(total_score),
                "immediate_download_max_mb": immediate_download_max_mb,
                "large_file_threshold_mb": large_file_threshold_mb,
                "sample_only_threshold_mb": sample_only_threshold_mb,
            },
        }
