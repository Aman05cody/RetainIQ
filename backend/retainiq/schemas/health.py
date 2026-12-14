from typing import Literal

from pydantic import BaseModel

from retainiq.core.config import AppEnvironment


class HealthResponse(BaseModel):
    status: Literal["ok"]
    service: Literal["retainiq-api"]
    environment: AppEnvironment


class VersionResponse(BaseModel):
    service: Literal["retainiq-api"]
    version: str
    api_version: Literal["v1"]


class ReadinessResponse(BaseModel):
    status: Literal["ready", "degraded"]
    checks: dict[str, Literal["ready", "unavailable", "disabled"]]
