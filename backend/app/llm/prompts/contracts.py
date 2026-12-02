"""Prompt profile and rendered prompt shapes."""

from typing import Literal

from pydantic import BaseModel, Field


class Profile(BaseModel):
    name: str
    version: str
    preamble: str = ""
    postscript: str = ""
    json_reminder: Literal["none", "short", "strict"] = "none"
    temperature: float | None = None
    max_tokens: int | None = None
    verbosity: Literal["normal", "concise"] = "normal"
    per_agent: dict[str, dict] = Field(default_factory=dict)


class RenderedPrompt(BaseModel):
    system: str
    temperature: float | None
    max_tokens: int | None
    profile: str
    prompt_version: str
