"""Concept graph shapes shared by authoring, the turn engine, and storage."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ConceptNode(BaseModel):
    id: str
    name: str
    area: str
    bar_depth: int = Field(default=2, ge=0, le=3)
    weight: float = Field(default=1.0, ge=0.1, le=3.0)
    seed_questions: list[str] = Field(default_factory=list, max_length=4)
    probes: list[str] = Field(default_factory=list, max_length=6)
    origin: Literal["authored", "flat", "dynamic"] = "authored"


class ConceptEdge(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    source: str = Field(alias="from")
    target: str = Field(alias="to")
    relation: Literal["prerequisite", "extends", "related"]


class ConceptGraph(BaseModel):
    version: int = 1
    nodes: list[ConceptNode]
    edges: list[ConceptEdge] = Field(default_factory=list)
    is_flat: bool = False

    @model_validator(mode="after")
    def _check(self) -> "ConceptGraph":
        ids = [node.id for node in self.nodes]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate concept node ids")
        known = set(ids)
        self.edges = [edge for edge in self.edges if edge.source in known and edge.target in known]
        if not self.is_flat:
            authored = sum(1 for node in self.nodes if node.origin == "authored")
            if authored and not 6 <= authored <= 30:
                raise ValueError("authored graphs need between 6 and 30 nodes")
        return self
