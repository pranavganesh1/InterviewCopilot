"""Shared upload contracts.

Pure module: no database, HTTP client or LLM-gateway imports. Pydantic types and
limits shared by the upload guard live here.
"""

from pydantic import BaseModel, Field

MAX_RESUME_BYTES = 10 * 1024 * 1024  # 10 MB


class _UploadLimits(BaseModel):
    """Validated bounds applied by the guard (internal to the uploads module)."""

    max_bytes: int = Field(default=MAX_RESUME_BYTES, gt=0)
    chunk_size: int = Field(default=64 * 1024, gt=0)
