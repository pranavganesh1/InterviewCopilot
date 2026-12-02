"""Explorative turn decision. It still serialises as a legacy TurnDecision."""

from typing import ClassVar, Literal

from pydantic import BaseModel, Field

from app.agents.interviewer import TurnDecision
from app.interview.concept_graph.contracts import ConceptGraph
from app.interview.confidence.contracts import ConceptConfidence, ConceptUpdate

_LEGACY = {
    "wrap": "complete",
    "deepen": "follow_up",
    "coach": "follow_up",
    "revisit": "follow_up",
    "neighbour": "next_area",
    "switch": "next_area",
    "opening": "next_area",
}


class ExplorativeDecision(TurnDecision):
    SCHEMA_VERSION: ClassVar[str] = "explorative_turn@1"
    move: Literal["deepen", "neighbour", "switch", "revisit", "wrap", "coach"] = "deepen"
    target_concept: str = ""
    concept_updates: list[ConceptUpdate] = Field(default_factory=list)
    vague: bool = False
    press_reason: str = ""
    answer_tags: list[
        Literal[
            "no_example",
            "no_tradeoff",
            "no_complexity",
            "rambling",
            "hedging",
            "jargon_without_explanation",
            "strong_structure",
        ]
    ] = Field(default_factory=list)

    def legacy_decision(self) -> str:
        return _LEGACY.get(self.move, "follow_up")


class EngineResult(BaseModel):
    model_config = {"arbitrary_types_allowed": True}

    decision: TurnDecision
    move: str
    concept_id: str
    states: dict[str, ConceptConfidence]
    graph: ConceptGraph
    override_reason: str | None = None
    ladder_level: str = "direct"
    trace: dict = Field(default_factory=dict)
