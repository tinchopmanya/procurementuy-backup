from procurement_db.models.alert import Alert
from procurement_db.models.document import Document
from procurement_db.models.document_page_text import DocumentPageText
from procurement_db.models.extraction import ExtractedFact, ExtractionRun
from procurement_db.models.organization import Organization
from procurement_db.models.scoring import TenderScore
from procurement_db.models.source_ingestion import IngestionRun, RawRecord, SourceSnapshot, SourceSystem
from procurement_db.models.tender import Tender
from procurement_db.models.workflow import WorkflowTask

registry = [
    Organization,
    Tender,
    Alert,
    Document,
    DocumentPageText,
    ExtractionRun,
    ExtractedFact,
    TenderScore,
    WorkflowTask,
    SourceSystem,
    SourceSnapshot,
    IngestionRun,
    RawRecord,
]
