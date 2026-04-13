from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel


class DocumentMetadataResponse(BaseModel):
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
    created_at: datetime
    text_extraction_status: str
    text_extracted_at: datetime | None
    text_extraction_error: str | None
    file_size_bytes: int
    file_extension: str
    source_domain: str
    download_url: str
    metadata_json: dict
