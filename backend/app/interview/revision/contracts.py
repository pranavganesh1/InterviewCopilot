"""A concept that is due for another pass."""

from datetime import datetime

from pydantic import BaseModel


class DueConcept(BaseModel):
    concept: str
    track_id: str
    due_at: datetime
