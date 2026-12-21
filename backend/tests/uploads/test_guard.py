"""Upload guard: bounded reads, PDF magic, and HTTP-wiring smoke tests."""

from __future__ import annotations

import uuid
from typing import cast

import httpx
import pytest
from fastapi import UploadFile

from app.uploads import (
    MAX_RESUME_BYTES,
    InvalidUploadFormat,
    UploadTooLarge,
    read_upload_limited,
    validate_pdf_magic,
)


class _FakeUpload:
    """Tracks exactly how many bytes were consumed; mirrors UploadFile's async API."""

    def __init__(self, data: bytes, *, content_length: int | None = None) -> None:
        self._data = data
        self._pos = 0
        self.headers = {} if content_length is None else {"content-length": str(content_length)}
        self.read_bytes = 0
        self.closed = False

    async def read(self, size: int = -1) -> bytes:
        chunk = self._data[self._pos : self._pos + size if size >= 0 else None]
        self._pos += len(chunk)
        self.read_bytes += len(chunk)
        return chunk

    async def close(self) -> None:
        self.closed = True


@pytest.mark.asyncio
async def test_exact_max_is_accepted():
    data = b"%PDF-1.7\n" + b"x" * 55
    assert len(data) == 64
    fake = _FakeUpload(data, content_length=len(data))

    out = await read_upload_limited(cast(UploadFile, fake), max_bytes=64, chunk_size=8)

    assert out == data
    assert fake.read_bytes == len(data)
    assert fake.closed


@pytest.mark.asyncio
async def test_max_plus_one_is_rejected_without_full_read():
    data = b"%PDF-1.7\n" + b"x" * 1024
    fake = _FakeUpload(data)  # no Content-Length -> must detect while reading chunks

    with pytest.raises(UploadTooLarge) as exc:
        await read_upload_limited(cast(UploadFile, fake), max_bytes=64, chunk_size=16)

    assert exc.value.status == 413
    assert fake.read_bytes <= 64 + 16
    assert fake.read_bytes < len(data)
    assert fake.closed


@pytest.mark.asyncio
async def test_content_length_rejects_before_any_read():
    fake = _FakeUpload(b"x", content_length=MAX_RESUME_BYTES + 1)

    with pytest.raises(UploadTooLarge):
        await read_upload_limited(cast(UploadFile, fake))

    assert fake.read_bytes == 0
    assert fake.closed


def test_non_pdf_magic_is_rejected():
    with pytest.raises(InvalidUploadFormat) as exc:
        validate_pdf_magic(b"definitely not a pdf")
    assert exc.value.status == 415
    assert exc.value.code == "unsupported_media_type"

    validate_pdf_magic(b"%PDF-1.7\nvalid-enough header")


def test_empty_upload_is_rejected():
    with pytest.raises(InvalidUploadFormat):
        validate_pdf_magic(b"")


def _client_and_app(monkeypatch, *, stub_process: bool = True):
    """App with an auth-free user override and stubbed downstream processing."""
    import app.api.v1.vault as vault
    from app.api.deps import get_current_user
    from app.main import create_app

    class _User:
        id = uuid.uuid4()
        email = "task5@example.com"
        onboarding_completed_at = None

    called: list[str] = []

    async def fake_process(*_a, **_k):
        called.append("process")
        return {"items_created": [], "s3_key": "stub/key"}

    async def fake_list_items(*_a, **_k):
        return []

    if stub_process:
        monkeypatch.setattr(vault, "process_resume", fake_process)
    monkeypatch.setattr(vault, "list_items", fake_list_items)
    app = create_app()
    app.dependency_overrides[get_current_user] = lambda: _User()
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    return client, called


@pytest.mark.asyncio
async def test_api_ten_megabyte_pdf_succeeds(monkeypatch):
    client, called = _client_and_app(monkeypatch)
    data = b"%PDF-1.7\n" + b"x" * (MAX_RESUME_BYTES - 9)
    assert len(data) == MAX_RESUME_BYTES
    async with client:
        resp = await client.post(
            "/api/v1/vault/resume",
            headers={"X-Resume-Consent": "process"},
            files={"file": ("big.pdf", data, "application/pdf")},
        )
    assert resp.status_code == 200
    assert resp.json()["s3_key"] == "stub/key"
    assert called == ["process"]


@pytest.mark.asyncio
async def test_api_max_plus_one_returns_json_413(monkeypatch):
    client, called = _client_and_app(monkeypatch)
    data = b"%PDF-1.7\n" + b"x" * (MAX_RESUME_BYTES - 8)
    assert len(data) == MAX_RESUME_BYTES + 1
    async with client:
        resp = await client.post(
            "/api/v1/vault/resume",
            headers={"X-Resume-Consent": "process"},
            files={"file": ("big.pdf", data, "application/pdf")},
        )
    assert resp.status_code == 413
    assert resp.json()["detail"]["code"] == "file_too_large"
    assert resp.json()["correlation_id"]
    assert called == []


@pytest.mark.asyncio
async def test_api_non_pdf_magic_returns_415(monkeypatch):
    # Real process_resume is needed here: the magic check lives in the service.
    client, called = _client_and_app(monkeypatch, stub_process=False)
    async with client:
        resp = await client.post(
            "/api/v1/vault/resume",
            headers={"X-Resume-Consent": "process"},
            files={"file": ("fake.pdf", b"plain text in a pdf costume", "application/pdf")},
        )
    assert resp.status_code == 415
    assert resp.json()["detail"]["code"] == "unsupported_media_type"
    assert called == []
