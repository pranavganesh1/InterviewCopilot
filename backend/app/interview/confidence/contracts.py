"""Per-concept confidence shapes. The update rule lives in _update.py."""

from pydantic import BaseModel, Field


class ConceptUpdate(BaseModel):
    concept_id: str
    demonstrated_depth: int = Field(ge=0, le=3)
    evidence_quote: str = ""
    vague: bool = False
    contradiction: bool = False


class ConceptEvidence(BaseModel):
    turn_index: int
    depth: int
    quote: str
    vague: bool
    weight: float


class ConceptConfidence(BaseModel):
    concept_id: str
    depth_estimate: float = 0.0
    confidence: float = 0.0
    weight_sum: float = 0.0
    attempts: int = 0
    vague_count: int = 0
    evidence: list[ConceptEvidence] = Field(default_factory=list)


class ConfidenceParams(BaseModel):
    w_evidenced: float = 1.0
    w_unquoted: float = 0.6
    w_vague: float = 0.4
    assisted_factor: float = 0.5
    saturation: float = 1.5
    max_confidence: float = 0.95
    contradiction_penalty: float = 0.7
    vague_depth_cap: int = 1
