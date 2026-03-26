from pydantic import BaseModel


class BasicHealthResponse(BaseModel):
    status: str
    service: str


class DependencyHealthResponse(BasicHealthResponse):
    latency_ms: int

