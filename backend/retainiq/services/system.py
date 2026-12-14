from retainiq.core.config import Settings
from retainiq.schemas.health import HealthResponse, VersionResponse

SERVICE_NAME = "retainiq-api"
API_VERSION = "v1"


def get_health(settings: Settings) -> HealthResponse:
    return HealthResponse(status="ok", service=SERVICE_NAME, environment=settings.app_env)


def get_version(settings: Settings) -> VersionResponse:
    return VersionResponse(service=SERVICE_NAME, version=settings.app_version, api_version=API_VERSION)
