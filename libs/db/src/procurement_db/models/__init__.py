from procurement_db.models.alert import Alert
from procurement_db.models.discovery import DatasetCatalog, DatasetResource, DownloadDecision, DownloadRun, ResourcePriorityScore
from procurement_db.models.document import Document
from procurement_db.models.document_segment import DocumentSegment
from procurement_db.models.document_page_text import DocumentPageText
from procurement_db.models.enrichment import DgiCertificateCheck, FxRate, Supplier, SupplierAwardHistory, TcrResolution
from procurement_db.models.extraction import ExtractedFact, ExtractionRun
from procurement_db.models.identity import (
    Entity,
    EntityIdentifier,
    EntityIdentifierConflict,
    EntityMatchReview,
    IdentifierSchemeCatalog,
    SupplierView,
)
from procurement_db.models.organization import Organization
from procurement_db.models.scoring import TenderScore
from procurement_db.models.source_ingestion import IngestionRun, RawRecord, SourceSnapshot, SourceSystem
from procurement_db.models.tender import Tender
from procurement_db.models.workflow import WorkflowTask
from procurement_db.models.workspace import AlertProfile, SavedSearch, TenderWatch, UserPreference, Workspace, WorkspaceMember

registry = [
    Organization,
    Workspace,
    WorkspaceMember,
    UserPreference,
    SavedSearch,
    AlertProfile,
    TenderWatch,
    Tender,
    Alert,
    Document,
    DocumentSegment,
    DatasetCatalog,
    DatasetResource,
    DocumentPageText,
    DownloadDecision,
    DownloadRun,
    ExtractionRun,
    ExtractedFact,
    Supplier,
    IdentifierSchemeCatalog,
    Entity,
    EntityIdentifier,
    EntityIdentifierConflict,
    EntityMatchReview,
    SupplierView,
    DgiCertificateCheck,
    FxRate,
    SupplierAwardHistory,
    TcrResolution,
    TenderScore,
    WorkflowTask,
    ResourcePriorityScore,
    SourceSystem,
    SourceSnapshot,
    IngestionRun,
    RawRecord,
]
