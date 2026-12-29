"""上传限额 7 例：51MB 分块（无 Content-Length）必须 413 且不落盘；50MB 接受；空文件 422。"""
from __future__ import annotations

import asyncio
import hashlib

import httpx
import pytest

from conftest import (
    MAX_UPLOAD_BYTES,
    MEDIA_ROOT,
    chunked_multipart,
    create_receipt,
    media_files,
    normal_multipart,
)


async def _run_over_limit() -> dict:
    from app.main import app

    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    async with httpx.AsyncClient(
        transport=transport, base_url="http://testserver", timeout=180.0
    ) as client:
        receipt = await create_receipt(client, title="51MB分块超额验证单")
        before_files = media_files()
        before_atts = (
            await client.get(f"/api/receipts/{receipt['id']}/attachments")
        ).json()
        content_type, generator = chunked_multipart(
            "51MB-分块凭证.bin", MAX_UPLOAD_BYTES + 1024 * 1024
        )
        response = await client.post(
            f"/api/receipts/{receipt['id']}/attachments",
            headers={"Content-Type": content_type},
            content=generator,
        )
        after_files = media_files()
        after_atts = (
            await client.get(f"/api/receipts/{receipt['id']}/attachments")
        ).json()
        return {
            "response": response,
            "receipt": receipt,
            "before_files": before_files,
            "after_files": after_files,
            "before_atts": before_atts,
            "after_atts": after_atts,
        }


@pytest.fixture(scope="module")
def over_limit_run(seeded_database: dict) -> dict:
    return asyncio.run(_run_over_limit())


def test_u1_chunked_51mb_without_content_length_returns_413(over_limit_run: dict):
    response: httpx.Response = over_limit_run["response"]
    lower_headers = {key.lower() for key in response.request.headers}
    assert "content-length" not in lower_headers
    assert response.status_code == 413, (
        f"expected 413, got {response.status_code}: {response.text[:300]}"
    )
    detail = response.json().get("detail")
    assert isinstance(detail, dict)
    assert detail.get("code") == "file_too_large"


def test_u2_chunked_51mb_leaves_media_dir_unchanged(over_limit_run: dict):
    assert over_limit_run["before_files"] == over_limit_run["after_files"], (
        "超额上传改动了 media 目录："
        f"before={len(over_limit_run['before_files'])}, "
        f"after={len(over_limit_run['after_files'])}"
    )
    assert not any(
        name.endswith(".part") for name in over_limit_run["after_files"]
    )
    assert not any(
        "51MB" in name for name in over_limit_run["after_files"]
    )


def test_u3_chunked_51mb_creates_no_attachment_row(over_limit_run: dict):
    assert over_limit_run["before_atts"] == []
    assert over_limit_run["after_atts"] == [], (
        "超额上传仍在数据库写入附件记录："
        f"{over_limit_run['after_atts']}"
    )


@pytest.mark.asyncio
async def test_u4_chunked_50mb_returns_201_and_persists_file(client):
    receipt = await create_receipt(client, title="50MB分块合法验证单")
    before = set(media_files())
    content_type, generator = chunked_multipart(
        "50MB-合法分块凭证.bin", MAX_UPLOAD_BYTES
    )
    expected_sha = hashlib.sha256(b"R" * MAX_UPLOAD_BYTES).hexdigest()
    response = await client.post(
        f"/api/receipts/{receipt['id']}/attachments",
        headers={"Content-Type": content_type},
        content=generator,
    )
    assert response.status_code == 201, response.text[:300]
    body = response.json()
    assert body["size_bytes"] == MAX_UPLOAD_BYTES
    assert body["sha256"] == expected_sha
    saved = MEDIA_ROOT / body["stored_name"]
    assert saved.exists() and saved.stat().st_size == MAX_UPLOAD_BYTES
    assert hashlib.sha256(saved.read_bytes()).hexdigest() == expected_sha
    assert set(media_files()) == before | {body["stored_name"]}
    listed = (
        await client.get(f"/api/receipts/{receipt['id']}/attachments")
    ).json()
    assert [item["id"] for item in listed] == [body["id"]]


@pytest.mark.asyncio
async def test_u5_empty_file_returns_422(client):
    receipt = await create_receipt(client, title="空文件验证单")
    before = media_files()
    content_type, body = normal_multipart("空凭证.pdf", 0)
    response = await client.post(
        f"/api/receipts/{receipt['id']}/attachments",
        headers={"Content-Type": content_type},
        content=body,
    )
    assert response.status_code == 422, response.text[:300]
    detail = response.json().get("detail")
    assert isinstance(detail, dict) and detail.get("code") == "empty_file"
    assert media_files() == before


@pytest.mark.asyncio
async def test_u6_normal_50mb_with_content_length_returns_201(client):
    receipt = await create_receipt(client, title="50MB带Content-Length验证单")
    before = set(media_files())
    content_type, body = normal_multipart("50MB-合法凭证.bin", MAX_UPLOAD_BYTES)
    expected_sha = hashlib.sha256(b"R" * MAX_UPLOAD_BYTES).hexdigest()
    response = await client.post(
        f"/api/receipts/{receipt['id']}/attachments",
        headers={"Content-Type": content_type},
        content=body,
    )
    assert response.status_code == 201, response.text[:300]
    payload = response.json()
    assert payload["size_bytes"] == MAX_UPLOAD_BYTES
    assert payload["sha256"] == expected_sha
    saved = MEDIA_ROOT / payload["stored_name"]
    assert saved.exists() and saved.stat().st_size == MAX_UPLOAD_BYTES
    assert set(media_files()) == before | {payload["stored_name"]}


@pytest.mark.asyncio
async def test_u7_chunked_empty_body_without_content_length_returns_422(client):
    receipt = await create_receipt(client, title="分块空文件验证单")
    before = media_files()
    content_type, generator = chunked_multipart("空分块凭证.pdf", 0)
    response = await client.post(
        f"/api/receipts/{receipt['id']}/attachments",
        headers={"Content-Type": content_type},
        content=generator,
    )
    assert response.status_code == 422, response.text[:300]
    detail = response.json().get("detail")
    assert isinstance(detail, dict) and detail.get("code") == "empty_file"
    assert media_files() == before
