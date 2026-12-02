"""Execution sandbox hook. Disabled until the sandbox requirements are met."""

from app.interview.coding.contracts import RunResult


class NoopRunner:
    async def run(self, language: str, source: str, tests: list[dict]) -> RunResult:
        del language, source, tests
        raise NotImplementedError(
            "execution sandbox not enabled; see docs/design/coding-sandbox-requirements.md"
        )
