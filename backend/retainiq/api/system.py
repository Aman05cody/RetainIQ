from fastapi import APIRouter, Request

from retainiq.schemas.health import HealthResponse, VersionResponse
from retainiq.services.system import get_health, get_version

router = APIRouter(tags=["system"])


@router.get("/health")
def health(request: Request) -> HealthResponse:
    return get_health(request.app.state.settings)


@router.get("/version")
def version(request: Request) -> VersionResponse:
    return get_version(request.app.state.settings)
