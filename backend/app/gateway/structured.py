import copy
import json
import re

import httpx
from motor.motor_asyncio import AsyncIOMotorDatabase
from pydantic import BaseModel, ValidationError

from app.core.logging import get_logger
from app.gateway._capabilities import capabilities_for, provider_of
from app.gateway.llm import LLMCause, LLMGatewayError, chat_completion, get_http_client
from app.llm_access import Owner, Purpose, require_owner, resolve_chain

log = get_logger(__name__)

_FENCE_RE = re.compile(r"^\s*```(?:json)?\s*([\s\S]*?)\s*```\s*$", re.IGNORECASE)


def gemini_safe_schema(schema: dict) -> dict:
    """Flatten a JSON schema for Gemini: drop unsupported keywords/$defs."""
    unsupported = {
        "additionalProperties",
        "$defs",
        "definitions",
        "$schema",
        "default",
        "title",
        "examples",
        "const",
    }

    defs = {**schema.get("definitions", {}), **schema.get("$defs", {})}

    def _walk(node: object, seen: frozenset[str] = frozenset()) -> object:
        if isinstance(node, list):
            return [_walk(x, seen) for x in node]
        if not isinstance(node, dict):
            return node
        ref = node.get("$ref")
        if isinstance(ref, str):
            # Inline the target: without it the model never sees nested field
            # names and invents its own. Recursive refs stop at one level.
            name = ref.rsplit("/", 1)[-1]
            if name in defs and name not in seen:
                siblings = {k: v for k, v in node.items() if k != "$ref"}
                return _walk({**defs[name], **siblings}, seen | {name})
        out: dict = {}
        for key, val in node.items():
            if key in unsupported or key == "$ref":
                continue
            if key == "properties" and isinstance(val, dict):
                # Keys here are field names, not schema keywords.
                out[key] = {field: _walk(sch, seen) for field, sch in val.items()}
                continue
            out[key] = _walk(val, seen)
        # Gemini prefers explicit object typing.
        if out.get("type") == "object" and "properties" in out:
            out.setdefault("required", list(out["properties"].keys()))
        return out

    return _walk(copy.deepcopy(schema))  # type: ignore[return-value]


def response_format_for(
    litellm_model: str | None, schema: type[BaseModel], repair_mode: bool
) -> dict | None:
    """json_schema, json_object, or None (prompt-only) for one resolved model.

    Known models (see ``_capabilities``) get a JSON schema; any other model gets JSON
    mode without schema enforcement. Repair mode is always prompt-only.
    """
    caps = capabilities_for(litellm_model)
    if repair_mode or (not caps.json_schema and not caps.json_mode):
        return None
    if caps.json_schema:
        raw = schema.model_json_schema()
        if provider_of(litellm_model) == "gemini":
            raw = gemini_safe_schema(raw)
        return {
            "type": "json_schema",
            "json_schema": {"name": schema.__name__, "schema": raw},
        }
    return {"type": "json_object"}


def parse_json_content(raw: str) -> object:
    """Parse model JSON; tolerate markdown fences and leading/trailing noise."""
    text = (raw or "").strip()
    if not text:
        raise json.JSONDecodeError("empty", raw or "", 0)
    m = _FENCE_RE.match(text)
    if m:
        text = m.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Extract first {...} or [...] object if the model added prose.
        start_obj = text.find("{")
        start_arr = text.find("[")
        if start_obj < 0 and start_arr < 0:
            raise
        if start_arr >= 0 and (start_obj < 0 or start_arr < start_obj):
            start, end_char = start_arr, "]"
        else:
            start, end_char = start_obj, "}"
        end = text.rfind(end_char)
        if end <= start:
            raise
        return json.loads(text[start : end + 1])


async def structured_completion(
    client: httpx.AsyncClient | None = None,
    *,
    system: str,
    user_payload: dict,
    schema: type[BaseModel],
    model: str = "structured-json",
    mongo_db: AsyncIOMotorDatabase | None = None,
    request_id: str | None = None,
    temperature: float | None = None,
    meta: dict | None = None,
    max_attempts: int = 2,
    max_tokens: int | None = None,
    timeout_s: float | None = None,
    repair_attempts: int = 2,
    ctx: object | None = None,
    user_id: Owner | None = None,
    purpose: Purpose = "default",
) -> BaseModel:
    """Ask for JSON, validate against schema, repair once, then give up.

    Agents use this for every structured decision. Raises LLMGatewayError if
    the model cannot produce schema-valid JSON. Repair calls use max_attempts=1
    so a formatting miss does not fan out across the full fallback chain twice.
    """
    from app.gateway.mock import mock_mode_enabled

    owner = require_owner(user_id)
    http = client or await get_http_client()
    start_index = 0
    if ctx is not None:
        # The resilience ladder escalates down the caller's model order.
        start_index = int(getattr(ctx, "model_index", 0) or 0)
        if getattr(ctx, "repair_mode", False):
            repair_attempts = max(int(repair_attempts), 2)
            system = f"{system}\nRepair mode: return only schema-valid JSON. No markdown fences."
    repair = bool(getattr(ctx, "repair_mode", False)) if ctx is not None else False
    # Resolve once: the first route decides the prompt's schema style, and the same
    # entries are reused by every attempt (and by the gateway) so there is no second lookup.
    entries = None if mock_mode_enabled(model) else await resolve_chain(owner, purpose=purpose)
    first_model = (
        entries[min(max(start_index, 0), len(entries) - 1)].litellm_model if entries else None
    )
    raw_schema = schema.model_json_schema()
    shown = gemini_safe_schema(raw_schema) if provider_of(first_model) == "gemini" else raw_schema
    schema_json = json.dumps(shown, separators=(",", ":"))
    reminder = (
        "Return only JSON."
        if response_format_for(first_model, schema, repair) is None
        else "Respond with ONLY valid JSON matching this JSON schema."
    )
    messages: list[dict] = [
        {
            "role": "system",
            "content": f"{system}\n\n{reminder}\n{schema_json}",
        },
        {"role": "user", "content": json.dumps(user_payload, separators=(",", ":"))},
    ]
    last_error: Exception | None = None
    used_plain_json = False
    repairs = max(1, min(int(repair_attempts), 2))

    for attempt in range(repairs):
        plain = repair or used_plain_json

        def response_format(litellm_model: str, plain: bool = plain) -> dict | None:
            return response_format_for(litellm_model, schema, plain)

        # First try may use caller's max_attempts; repair tries once on primary chain.
        attempt_budget = max_attempts if attempt == 0 else 1
        try:
            raw = await chat_completion(
                http,
                model=model,
                messages=messages,
                mongo_db=mongo_db,
                request_id=request_id,
                temperature=temperature,
                response_format=response_format,
                meta=meta,
                max_attempts=attempt_budget,
                max_tokens=max_tokens,
                timeout_s=timeout_s,
                user_id=user_id,
                purpose=purpose,
                start_index=start_index,
                entries=entries,
            )
        except LLMGatewayError as exc:
            if exc.cause == LLMCause.schema_rejected and not used_plain_json:
                used_plain_json = True
                last_error = exc
                continue
            raise
        try:
            data = parse_json_content(raw)
            return schema.model_validate(data)
        except (json.JSONDecodeError, ValidationError, TypeError, ValueError) as exc:
            last_error = exc
            err_detail = str(exc).replace("\n", " ")[:240]
            log.warning(
                "structured_parse_or_validate_failed",
                model=model,
                schema=schema.__name__,
                attempt=attempt + 1,
                error_class=type(exc).__name__,
                error=err_detail,
                request_id=request_id,
            )
            if attempt >= repairs - 1:
                break
            # Keep repair prompts short — do not re-send huge invalid blobs.
            snippet = (raw or "")[:400]
            messages.append({"role": "assistant", "content": snippet})
            messages.append(
                {
                    "role": "user",
                    "content": (
                        f"Your previous output was invalid ({type(exc).__name__}): "
                        f"{err_detail}. "
                        "Respond with ONLY corrected JSON matching the required schema. "
                        "No markdown fences. Use only allowed enum values; "
                        "details must be an object of string values."
                    ),
                }
            )
    err_name = type(last_error).__name__ if last_error else "unknown"
    err_detail = str(last_error).replace("\n", " ")[:240] if last_error is not None else ""
    log.warning(
        "structured_output_exhausted",
        model=model,
        schema=schema.__name__,
        error_class=err_name,
        error=err_detail,
        request_id=request_id,
    )
    raise LLMGatewayError(
        f"structured output invalid after repair retry: {err_name}",
        cause=LLMCause.schema_rejected,
        retry_after_seconds=8.0,
    )
