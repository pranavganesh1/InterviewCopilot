"""Alias specs and capability flags. Values are the config contract."""

from typing import Literal

from pydantic import BaseModel, Field


class Capabilities(BaseModel):
    json_schema: bool
    json_mode: bool
    streaming: bool
    max_context: int
    timeout_s: float
    cost_per_1k_in: float
    cost_per_1k_out: float
    tier: Literal["premium", "standard", "cheap", "local"]


class AliasSpec(BaseModel):
    alias: str
    provider: Literal["groq", "gemini", "openrouter", "local", "mock"]
    role: Literal["chat", "json", "embedding"]
    requires_env: list[str] = Field(default_factory=list)
    capabilities: Capabilities
    profile: str = "default"
