"""Regressions: brief authoring schema and BYOK routing/probing."""

from pathlib import Path

import pytest

from app.agents.track_creator import InterviewBriefContent
from app.api.v1.providers import probe_connection
from app.gateway.llm import generation_params
from app.gateway.structured import gemini_safe_schema


def test_safe_schema_keeps_nested_field_names():
    props = gemini_safe_schema(InterviewBriefContent.model_json_schema())["properties"]
    assert "topic" in props["question_areas"]["items"]["properties"]
    assert "area" in props["question_bank"]["items"]["properties"]
    assert "name" in props["competencies"]["items"]["properties"]
    # Optional nested model (anyOf with null) is inlined too.
    assert "uses_code" in str(props["domain_profile"])


def test_safe_schema_keeps_properties_named_like_keywords():
    raw = {"type": "object", "properties": {"title": {"type": "string", "title": "Title"}}}
    assert gemini_safe_schema(raw)["properties"] == {"title": {"type": "string"}}


@pytest.mark.parametrize(
    ("provider", "method", "path"),
    [
        ("openrouter", "GET", "/api/v1/key"),
        ("nim", "POST", "/v1/chat/completions"),
        ("gemini", "GET", "/v1beta/models"),
        ("groq", "GET", "/openai/v1/models"),
    ],
)
async def test_probe_uses_authenticated_endpoint(monkeypatch, provider, method, path):
    import httpx

    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request.method, request.url.path))
        return httpx.Response(401)

    real = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kw: real(transport=httpx.MockTransport(handler), **kw),
    )
    result = await probe_connection(provider, "k")
    assert seen == [(method, path)]
    assert not result.ok
    assert result.error_label == "AuthenticationError"


@pytest.mark.parametrize("prefix", ["groq", "gemini", "openrouter", "nim"])
def test_litellm_routes_any_saved_model_alias(prefix):
    config = Path(__file__).resolve().parents[2] / "infra" / "litellm" / "config.yaml"
    if not config.exists():
        pytest.skip("infra config not mounted")
    assert f'model_name: "{prefix}/*"' in config.read_text()


def test_brief_tolerates_null_optional_fields():
    brief = InterviewBriefContent.model_validate(
        {
            "summary": "s",
            "clarification_message": None,
            "domain_profile": None,
            "question_areas": [{"topic": "t", "guidance": None}],
        }
    )
    assert brief.clarification_message == ""
    assert brief.question_areas[0].guidance == ""


@pytest.mark.parametrize(
    ("model", "expected_tokens", "effort"),
    [
        ("structured-json", 100, None),
        ("structured-json-gemini", 4196, "low"),
        ("gemini/gemini-3.5-flash", 4196, "low"),
        ("openrouter/nvidia/nemotron-3-ultra-550b-a55b:free", 4196, None),
    ],
)
def test_reasoning_models_get_token_headroom(model, expected_tokens, effort):
    params = generation_params(model, 100)
    assert params["max_tokens"] == expected_tokens
    assert params.get("reasoning_effort") == effort
