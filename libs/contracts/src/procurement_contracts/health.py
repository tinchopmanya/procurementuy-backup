from dataclasses import dataclass


@dataclass(slots=True)
class HealthStatus:
    service: str
    status: str
    latency_ms: int | None = None

