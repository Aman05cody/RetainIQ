"""ASGI body caps and bounded process-local IP rate buckets."""

from collections import OrderedDict
from threading import Lock
from time import monotonic

from starlette.requests import Request

from retainiq.api.errors import error_response


class LimitsMiddleware:
    def __init__(self, app, settings):
        self.app, self.settings = app, settings
        self.buckets = OrderedDict()
        self.lock = Lock()

    def admitted(self, key, capacity):
        now = monotonic()
        with self.lock:
            tokens, then = self.buckets.pop(key, (capacity, now))
            tokens = min(capacity, tokens + (now - then) * capacity / 60)
            decision = tokens >= 1
            self.buckets[key] = (tokens - int(decision), now)
            if len(self.buckets) > 2048:
                self.buckets.popitem(last=False)
            return decision

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        request = Request(scope, receive)
        path = scope["path"]
        if path.startswith("/api/") and "/health" not in path:
            demo = "/demo/" in path
            host = scope.get("client")
            key = (host[0] if host else "unknown", demo)
            cap = (
                self.settings.demo_rate_per_minute
                if demo
                else self.settings.rate_per_minute
            )
            if not self.admitted(key, cap):
                response = error_response(
                    request,
                    429,
                    "rate_limited",
                    "The request limit has been reached.",
                    headers={"Retry-After": "1"},
                )
                return await response(scope, receive, send)
        if request.method not in ("POST", "PUT", "PATCH"):
            return await self.app(scope, receive, send)
        max_size = self.settings.request_bytes
        size = request.headers.get("content-length")
        if size is not None and (not size.isdecimal() or len(size) > 10):
            return await error_response(
                request, 400, "invalid_length", "Invalid Content-Length."
            )(scope, receive, send)
        if size is not None and int(size) > max_size:
            return await error_response(
                request, 413, "payload_too_large", "The request body exceeds the limit."
            )(scope, receive, send)
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body.extend(message.get("body", b""))
            if len(body) > max_size:
                return await error_response(
                    request,
                    413,
                    "payload_too_large",
                    "The request body exceeds the limit.",
                )(scope, receive, send)
            if not message.get("more_body"):
                break

        sent = False

        async def bounded_receive():
            nonlocal sent
            if sent:
                return await receive()
            sent = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        return await self.app(scope, bounded_receive, send)
