"""Public API for bounded, format-checked resume uploads."""

from app.uploads._guard import (
    InvalidUploadFormat,
    UploadError,
    UploadTooLarge,
    read_upload_limited,
    validate_pdf_magic,
)
from app.uploads.contracts import MAX_RESUME_BYTES

__all__ = [
    "MAX_RESUME_BYTES",
    "InvalidUploadFormat",
    "UploadError",
    "UploadTooLarge",
    "read_upload_limited",
    "validate_pdf_magic",
]
