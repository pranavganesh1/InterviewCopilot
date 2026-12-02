"""Coding workspace contracts. Execution is not enabled."""

from typing import Literal, Protocol

from pydantic import BaseModel


class RunResult(BaseModel):
    passed: int = 0
    failed: int = 0
    output: str = ""
    error: str = ""


class DiagramArtifact(BaseModel):
    kind: Literal["mermaid", "excalidraw", "image"]
    content: str
    caption: str = ""


class CodeRunner(Protocol):
    async def run(self, language: str, source: str, tests: list[dict]) -> RunResult:
        """Execute candidate code. Not available in this release."""
