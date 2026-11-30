"""Prometheus metrics for the API and the worker."""

import time

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from starlette.responses import Response

REQUESTS = Counter("ic_http_requests_total", "HTTP requests", ["route", "status"])
LATENCY = Histogram("ic_http_request_seconds", "HTTP request latency", ["route"])
LLM_CALLS = Counter("ic_llm_calls_total", "LLM calls", ["alias", "outcome"])


def metrics_payload() -> Response:
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


class MetricsMiddleware:
    """Record one sample per HTTP request without buffering the body."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        path = scope.get("path") or ""
        status = {"code": 500}
        started = time.perf_counter()

        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                status["code"] = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            REQUESTS.labels(route=path, status=str(status["code"])).inc()
            LATENCY.labels(route=path).observe(time.perf_counter() - started)
