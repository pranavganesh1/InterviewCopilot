import httpx
import pytest
from pydantic import TypeAdapter, ValidationError
from sqlalchemy.exc import OperationalError

from app.gateway.llm import LLMCause, LLMGatewayError
from app.resilience import classify


def _schema_error() -> ValidationError:
    try:
        TypeAdapter(int).validate_python("nope")
    except ValidationError as exc:
        return exc
    raise AssertionError("expected ValidationError")


def _http(status: int) -> httpx.HTTPStatusError:
    request = httpx.Request("GET", "http://example.test/llm")
    response = httpx.Response(status, request=request)
    return httpx.HTTPStatusError("status", request=request, response=response)


@pytest.mark.parametrize(
    ("exc", "expected"),
    [
        (LLMGatewayError("rl", cause=LLMCause.rate_limited), "rate_limit"),
        (LLMGatewayError("to", cause=LLMCause.timeout), "timeout"),
        (LLMGatewayError("schema", cause=LLMCause.schema_rejected), "schema"),
        (LLMGatewayError("auth", cause=LLMCause.auth_failed), "auth"),
        (LLMGatewayError("net", cause=LLMCause.network), "connection"),
        (LLMGatewayError("over", cause=LLMCause.overloaded), "upstream_5xx"),
        (httpx.TimeoutException("slow"), "timeout"),
        (httpx.ConnectError("down"), "connection"),
        (_http(429), "rate_limit"),
        (_http(401), "auth"),
        (_http(400), "bad_request"),
        (_http(422), "validation"),
        (_http(503), "upstream_5xx"),
        (_schema_error(), "schema"),
        (OperationalError("SELECT 1", {}, Exception("db down")), "connection"),
        (OSError("socket down"), "connection"),
        (RuntimeError("nope"), "unknown"),
    ],
)
def test_classify_maps_known_errors(exc, expected):
    assert classify(exc) == expected
