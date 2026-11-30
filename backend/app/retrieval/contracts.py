"""Vector documents and search hits. Payload scope is part of the contract."""

from typing import Literal

from pydantic import BaseModel, Field, model_validator


class VectorDoc(BaseModel):
    id: str
    collection: Literal["concepts", "vault_items"]
    text: str
    payload: dict = Field(default_factory=dict)

    @model_validator(mode="after")
    def _scoped_payload(self) -> "VectorDoc":
        if self.collection == "vault_items" and "user_id" not in self.payload:
            raise ValueError("vault_items payload requires user_id")
        if self.collection == "concepts" and "track_id" not in self.payload:
            raise ValueError("concepts payload requires track_id")
        return self


class Hit(BaseModel):
    id: str
    score: float
    payload: dict
