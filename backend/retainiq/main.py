"""RetainIQ ASGI application factory."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from retainiq.api.v1.accounts import router as accounts_router
from retainiq.api.v1.billing import router as billing_router
from retainiq.api.errors import ErrorResponse, register_exception_handlers
from retainiq.api.system import router as system_router
from retainiq.api.v1.routes import router as platform_router
from retainiq.core.config import Settings
from retainiq.core.logging import configure_logging
from retainiq.core.runtime import Runtime
from retainiq.dependencies.auth import SupabaseTokens
from retainiq.jobs.worker import Worker
from retainiq.middleware.limits import LimitsMiddleware
from retainiq.middleware.requests import RequestContextMiddleware
from retainiq.schemas.health import ReadinessResponse
from retainiq.services.system import API_VERSION, get_health


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings if settings is not None else Settings()
    configure_logging(settings.log_level)
    runtime = Runtime(settings)

    @asynccontextmanager
    async def lifespan(app):
        await run_in_threadpool(runtime.open)
        worker = Worker(runtime) if runtime.worker_pool else None
        if worker:
            worker.start()
        try:
            yield
        finally:
            if worker:
                await run_in_threadpool(worker.close)
            await run_in_threadpool(runtime.close)

    app = FastAPI(
        title="RetainIQ API",
        description="Workspace versioned APIs and an isolated public benchmark demo.",
        version=settings.app_version,
        lifespan=lifespan,
        responses={500: {"model": ErrorResponse, "description": "Internal error"}},
    )
    app.state.settings = settings
    app.state.runtime = runtime
    app.state.tokens = SupabaseTokens(settings)
    register_exception_handlers(app)
    app.add_middleware(LimitsMiddleware, settings=settings)
    app.add_middleware(RequestContextMiddleware)
    hosts = settings.trusted_hosts
    if hosts is not None or settings.app_env in {"production", "staging"}:
        if hosts and any("*" in host for host in hosts):
            raise ValueError("Use explicit trusted hostnames.")
        app.add_middleware(
            TrustedHostMiddleware, allowed_hosts=hosts or ["localhost", "127.0.0.1"]
        )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "X-Organization-ID",
            "Idempotency-Key",
        ],
        expose_headers=[
            "X-Request-ID",
            "Content-Disposition",
            "Location",
            "Retry-After",
        ],
    )
    prefix = f"/api/{API_VERSION}"
    app.include_router(system_router, prefix=prefix)
    app.include_router(platform_router, prefix=prefix)
    app.include_router(accounts_router, prefix=prefix)
    app.include_router(billing_router, prefix=prefix)

    @app.get(f"{prefix}/health/live", tags=["system"])
    def live():
        return get_health(settings)

    @app.get(
        f"{prefix}/health/ready",
        tags=["system"],
        response_model=ReadinessResponse,
        responses={
            503: {
                "model": ReadinessResponse,
                "description": "An enabled dependency is unavailable",
            }
        },
    )
    def ready():
        states = runtime.readiness()
        available = all(value in ("ready", "disabled") for value in states.values())
        return JSONResponse(
            ReadinessResponse(
                status="ready" if available else "degraded", checks=states
            ).model_dump(),
            status_code=200 if available else 503,
        )

    original_openapi = app.openapi

    def documented_openapi():
        schema = original_openapi()
        for path, operations in schema["paths"].items():
            if path.startswith(f"{prefix}/demo/"):
                for operation in operations.values():
                    operation["security"] = []
                    operation["parameters"] = [
                        parameter
                        for parameter in operation.get("parameters", [])
                        if parameter.get("name") != "X-Organization-ID"
                    ]
                    operation.setdefault(
                        "description",
                        "Compute or read within the public benchmark workspace.",
                    )
            else:
                for operation in operations.values():
                    for parameter in operation.get("parameters", []):
                        if parameter.get("name") == "X-Organization-ID":
                            parameter.update(
                                required=True,
                                schema={"type": "string", "format": "uuid"},
                            )
        return schema

    app.openapi = documented_openapi
    return app
