"""Optional OpenTelemetry. Stays off unless OTEL_ENABLED is true."""

import os
from contextlib import contextmanager

from app.core.logging import get_logger

log = get_logger(__name__)

_exporter = None
_ready = False


def enabled() -> bool:
    return os.environ.get("OTEL_ENABLED", "").lower() in {"1", "true", "yes"}


def shutdown_tracing() -> None:
    """Stop emitting spans. Tests call this so later cases stay untraced."""
    global _ready
    _ready = False


def use_exporter(exporter) -> None:
    """Test hook: send spans to an in-memory exporter instead of OTLP."""
    global _exporter
    _exporter = exporter


def setup_tracing(app) -> None:
    """Install a tracer and an HTTP span when tracing is enabled."""
    global _ready
    if not enabled():
        _ready = False
        return
    try:
        from opentelemetry import trace
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    except ImportError:
        log.warning("otel_extra_missing", module="core")
        _ready = False
        return

    provider = TracerProvider(resource=Resource.create({"service.name": "interviewcopilot"}))
    if _exporter is not None:
        provider.add_span_processor(SimpleSpanProcessor(_exporter))
    else:
        endpoint = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "").strip()
        if endpoint:
            from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

            provider.add_span_processor(SimpleSpanProcessor(OTLPSpanExporter(endpoint=endpoint)))
    trace.set_tracer_provider(provider)
    _ready = True
    try:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

        FastAPIInstrumentor.instrument_app(app)
    except Exception as exc:  # noqa: BLE001 — instrumentation is optional
        log.warning("otel_fastapi_skipped", module="core", error_class=type(exc).__name__)

    @app.middleware("http")
    async def _http_span(request, call_next):
        with span("http", method=request.method, path=request.url.path):
            return await call_next(request)


@contextmanager
def span(name: str, **attributes):
    """A named span. A no-op while tracing is off."""
    if not _ready:
        yield None
        return
    from opentelemetry import trace

    tracer = trace.get_tracer("interviewcopilot")
    with tracer.start_as_current_span(name) as current:
        for key, value in attributes.items():
            if value is not None:
                current.set_attribute(key, value)
        yield current
