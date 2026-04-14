from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class GraphNode(BaseModel):
    id: str
    type: str
    label: str
    status: str
    score: float | None = None
    source_ref: str = ""
    meta: dict[str, Any] = Field(default_factory=dict)


class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    type: str
    label: str
    weight: float = 1


class GraphResponseMeta(BaseModel):
    generated_at: datetime
    source: str
    filters: dict[str, Any] = Field(default_factory=dict)


class ProcurementGraphResponse(BaseModel):
    nodes: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)
    meta: GraphResponseMeta
