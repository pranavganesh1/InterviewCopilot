"""Bounded upload reads and format checks.

Pure module: it never imports SQLAlchemy, Motor, httpx or the LLM gateway, and
never logs or returns uploaded bytes. Errors carry a user-safe message plus the
status/code the API layer uses to build its error envelope.
"""

from __future__ import annotations

from fastapi import UploadFile

from app.uploads.contracts import MAX_RESUME_BYTES, _UploadLimits

_PDF_MAGIC = b"%PDF-"


class UploadError(Exception):
    """Base class for user-safe upload rejections."""

    status: int = 400
    code: str = "upload_error"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class UploadTooLarge(UploadError):
    status = 413
    code = "file_too_large"


class InvalidUploadFormat(UploadError):
    status = 415
    code = "unsupported_media_type"


def _declared_length(file: UploadFile) -> int | None:
    """Read a per-part Content-Length when supplied; ignore malformed values."""
    headers = getattr(file, "headers", None)
    raw = headers.get("content-length") if headers is not None else None
    try:
        length = int(raw)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    return length if length >= 0 else None


def _too_large_message(max_bytes: int) -> str:
    return f"Resume exceeds {max_bytes // (1024 * 1024)} MB"


async def read_upload_limited(
    file: UploadFile,
    *,
    max_bytes: int = MAX_RESUME_BYTES,
    chunk_size: int = 64 * 1024,
) -> bytes:
    """Read at most ``max_bytes`` in bounded chunks, always closing ``file``.

    A declared Content-Length is checked before any read. Otherwise the loop
    stops as soon as the next chunk would cross the limit, so neither memory
    nor the read buffer grows with an oversized upload.
    """
    limits = _UploadLimits(max_bytes=max_bytes, chunk_size=chunk_size)
    try:
        declared = _declared_length(file)
        if declared is not None and declared > limits.max_bytes:
            raise UploadTooLarge(_too_large_message(limits.max_bytes))

        chunks: list[bytes] = []
        total = 0
        while chunk := await file.read(limits.chunk_size):
            if total + len(chunk) > limits.max_bytes:
                raise UploadTooLarge(_too_large_message(limits.max_bytes))
            chunks.append(chunk)
            total += len(chunk)
        return b"".join(chunks)
    finally:
        await file.close()


def validate_pdf_magic(data: bytes) -> None:
    """Require the PDF file signature; never inspect or log payload contents."""
    if not isinstance(data, (bytes, bytearray)) or not bytes(data).startswith(_PDF_MAGIC):
        raise InvalidUploadFormat("Only PDF resumes are supported")
