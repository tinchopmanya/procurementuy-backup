import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class DocumentTextPageItem(BaseModel):
    page_number: int
    text_content: str
    extraction_method: str
    metadata_json: dict = Field(default_factory=dict)


class DocumentTextResponse(BaseModel):
    document_id: uuid.UUID
    document_type: str
    file_name: str
    text_extraction_status: str
    text_extracted_at: datetime | None
    pages: list[DocumentTextPageItem]
