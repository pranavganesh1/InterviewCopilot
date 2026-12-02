"""Render an agent system prompt from a template and a profile."""

import hashlib
import os
import re
from pathlib import Path
from string import Template

from app.llm.prompts._loader import load_profile
from app.llm.prompts.contracts import RenderedPrompt

_TEMPLATES = Path(__file__).with_name("templates")
_SPLIT = re.compile(r"\n---([A-Z_]+)---\n")


def _read_template(agent: str) -> str:
    path = _TEMPLATES / f"{agent}.md"
    return path.read_text(encoding="utf-8")


def section_text(agent: str, section: str = "default") -> str:
    raw = _read_template(agent)
    parts = _SPLIT.split(raw)
    sections = {"default": parts[0].strip()}
    for index in range(1, len(parts), 2):
        sections[parts[index].lower()] = parts[index + 1].strip()
    key = (section or "default").lower()
    if "strict" in sections:
        chosen = sections.get("strict" if key == "default" else key) or sections["strict"]
        head = sections["default"]
        return f"{head}\n\n{chosen}".strip() if head else chosen
    if key == "strict":
        key = "default"
    return sections.get(key, sections["default"])


def _profile_name(alias: str) -> str:
    env_key = "PROMPT_PROFILE_" + alias.upper().replace("-", "_")
    override = os.environ.get(env_key, "").strip()
    if override:
        return override
    return "default"


def render_prompt(agent: str, alias: str, **vars) -> RenderedPrompt:
    profile = load_profile(_profile_name(alias))
    raw = _read_template(agent)
    section = str(vars.get("mode") or vars.get("section") or "default")
    body = Template(section_text(agent, section)).safe_substitute(
        {key: "" if value is None else str(value) for key, value in vars.items()}
    )
    pieces = [body]
    if profile.preamble.strip():
        pieces.insert(0, profile.preamble.strip())
    if profile.verbosity == "concise":
        pieces.append("Be concise.")
    if profile.json_reminder == "short":
        pieces.append("Return only JSON.")
    elif profile.json_reminder == "strict":
        pieces.append("Return only JSON. No markdown fences. No prose.")
    if profile.postscript.strip():
        pieces.append(profile.postscript.strip())
    digest = hashlib.sha256(raw.encode()).hexdigest()[:8]
    version = f"{agent}@{digest}+{profile.name}@{profile.version}"
    return RenderedPrompt(
        system="\n".join(pieces),
        temperature=profile.temperature,
        max_tokens=profile.max_tokens,
        profile=profile.name,
        prompt_version=version,
    )


def attach_llm_metadata(
    detail: dict,
    *,
    alias: str,
    agent: str = "interviewer",
    mode: str = "strict",
    ladder_level: str = "direct",
    attempts: int = 1,
    schema_version: str = "turn_decision@2",
) -> dict:
    """Record which prompt scored a turn. Unknown aliases use the default chat alias."""
    from app.analytics import emit

    chosen = alias or "interview-chat"
    try:
        rendered = render_prompt(agent, chosen, mode=mode)
    except Exception:
        chosen = "interview-chat"
        rendered = render_prompt(agent, chosen, mode=mode)
    detail["llm"] = {
        "alias": chosen,
        "profile": rendered.profile,
        "prompt_version": rendered.prompt_version,
        "schema_version": schema_version,
        "ladder_level": ladder_level,
        "attempts": attempts,
    }
    emit(
        "prompt_profile_used",
        alias=chosen,
        profile=rendered.profile,
        prompt_version=rendered.prompt_version,
        agent=agent,
    )
    return detail
