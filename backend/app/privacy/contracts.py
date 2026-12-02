"""What a deletion removed, and what still needs a healer pass."""

from pydantic import BaseModel, Field


class DeletionReport(BaseModel):
    user_id: str
    aborted_sessions: int = 0
    postgres: bool = False
    mongo: bool = False
    qdrant: bool = False
    s3: bool = False
    errors: list[str] = Field(default_factory=list)
    queued: bool = False
