import uuid

from pydantic import BaseModel


class ExtractedFactItem(BaseModel):
    id: uuid.UUID
    document_id: uuid.UUID
    fact_name: str
    fact_value: str
    fact_value_text: str | None
    fact_value_num: float | None
    unit: str | None
    source_snippet: str
    page_from: int
    page_to: int
    confidence: float
    extractor_name: str


class ExtractedFactsResponse(BaseModel):
    items: list[ExtractedFactItem]
