import uuid
from datetime import datetime

from pydantic import BaseModel


class TenderListItem(BaseModel):
    id: uuid.UUID
    external_id: str
    title: str
    summary: str | None
    status: str
    published_at: datetime | None
    closing_at: datetime | None
    procurement_method: str | None
    source_record_id: str | None


class TenderListResponse(BaseModel):
    items: list[TenderListItem]


class TenderDocumentItem(BaseModel):
    id: uuid.UUID
    tender_id: uuid.UUID
    document_type: str
    file_name: str
    title: str | None
    source_url: str
    storage_path: str
    sha256: str
    mime_type: str | None
    downloaded_at: datetime | None


class TenderDocumentsResponse(BaseModel):
    items: list[TenderDocumentItem]
