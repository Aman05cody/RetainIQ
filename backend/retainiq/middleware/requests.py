import logging
from time import perf_counter
from uuid import uuid4

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from retainiq.api.errors import error_response

logger = logging.getLogger("retainiq.requests")


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        request_id = uuid4().hex
        request.state.request_id = request_id
        started = perf_counter()

        try:
            response = await call_next(request)
        except Exception as exc:
            logger.error(
                "request_failed",
                extra={
                    "fields": {
                        "request_id": request_id,
                        "exception_type": type(exc).__name__,
                    }
                },
            )
            response = error_response(
                request, 500, "internal_error", "The request failed."
            )

        response.headers["X-Request-ID"] = request_id
        route = request.scope.get("route")
        runtime = getattr(request.app.state, "runtime", None)
        if runtime:
            runtime.stats.event("http_requests", perf_counter() - started)
            if response.status_code >= 400:
                runtime.stats.event("http_errors")
        logger.info(
            "request_completed",
            extra={
                "fields": {
                    "request_id": request_id,
                    "method": request.method,
                    "route": getattr(route, "path", None),
                    "status": response.status_code,
                    "organization_ref": getattr(
                        request.state, "organization_ref", None
                    ),
                    "duration_ms": round((perf_counter() - started) * 1000, 2),
                }
            },
        )
        return response
