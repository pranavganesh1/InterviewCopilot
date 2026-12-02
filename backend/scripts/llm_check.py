"""Probe the admin default model order through LiteLLM (never prints keys or bodies).

Usage (from backend/):
  uv run python scripts/llm_check.py
  uv run python scripts/llm_check.py --structured

Provider keys live in the database (Admin -> Providers), so this resolves the admin
default order with the admin keys exactly as the gateway does and sends one tiny request
per entry. Do not run it with production keys in CI. It only prints status/cause/latency.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
import time
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings  # noqa: E402
from app.gateway.llm import LLMCause, classify_http_failure, request_api_key  # noqa: E402
from app.llm_access import SYSTEM, LlmNotConfigured, ResolvedEntry, resolve_chain  # noqa: E402


def _provider_code(body: object) -> str | None:
    if not isinstance(body, dict):
        return None
    err = body.get("error")
    if isinstance(err, dict):
        for key in ("code", "type", "status"):
            val = err.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()[:80]
    return None


async def _probe(
    client: httpx.AsyncClient,
    *,
    base: str,
    master_key: str,
    entry: ResolvedEntry,
    structured: bool,
) -> tuple[int | None, str, float]:
    payload: dict = {
        "model": entry.litellm_model,
        "messages": [
            {
                "role": "user",
                "content": (
                    'Reply with JSON {"ok":true} only.'
                    if structured
                    else "Reply with the single word pong."
                ),
            }
        ],
        "max_tokens": 16,
    }
    if key := request_api_key(entry):
        payload["api_key"] = key
    if entry.api_base:
        payload["api_base"] = entry.api_base
    if structured:
        payload["response_format"] = {"type": "json_object"}
    started = time.monotonic()
    try:
        resp = await client.post(
            f"{base.rstrip('/')}/v1/chat/completions",
            json=payload,
            headers={"Authorization": f"Bearer {master_key}"},
            timeout=20.0,
        )
    except httpx.TimeoutException:
        return None, LLMCause.timeout.value, (time.monotonic() - started) * 1000
    except httpx.HTTPError:
        return None, LLMCause.network.value, (time.monotonic() - started) * 1000
    latency = (time.monotonic() - started) * 1000
    body = None
    try:
        body = resp.json()
    except Exception:
        body = None
    cause = classify_http_failure(
        resp.status_code if resp.status_code >= 400 else None,
        provider_code=_provider_code(body),
    )
    if resp.status_code < 400:
        return resp.status_code, "ok", latency
    return resp.status_code, cause.value, latency


async def main() -> int:
    parser = argparse.ArgumentParser(description="Probe the admin default model order")
    parser.add_argument(
        "--structured",
        action="store_true",
        help="Also send a tiny JSON-mode request per entry",
    )
    args = parser.parse_args()
    settings = get_settings()
    try:
        entries = await resolve_chain(SYSTEM)
    except LlmNotConfigured:
        print("No admin model order with a usable key. Configure it in Admin -> Providers.")
        return 1
    print(f"{'model':<44} {'status':>6} {'cause':<16} {'ms':>8}")
    print("-" * 80)
    async with httpx.AsyncClient() as client:
        for entry in entries:
            for structured in (False, True) if args.structured else (False,):
                status, cause, ms = await _probe(
                    client,
                    base=settings.litellm_url,
                    master_key=settings.litellm_master_key,
                    entry=entry,
                    structured=structured,
                )
                label = f"{entry.litellm_model}{'+json' if structured else ''}"
                print(f"{label[:44]:<44} {str(status or '-'):>6} {cause:<16} {ms:8.0f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
