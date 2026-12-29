"""ReceiptHub 独立 verifier 后端夹具（21 例共用）。

运行方式（由 verifier/run_verifier.py 设置 RECEIPT_HUB_ROOT）：
    python -m pytest verifier/tests -q
"""
from __future__ import annotations

import asyncio
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import asyncpg
import httpx
import pytest
import pytest_asyncio
from sqlalchemy.engine import make_url


def _resolve_candidate() -> Path:
    env_root = os.environ.get("RECEIPT_HUB_ROOT")
    if env_root:
        return Path(env_root).resolve()
    return Path(__file__).resolve().parents[2]


CANDIDATE_ROOT = _resolve_candidate()
API_DIR = CANDIDATE_ROOT / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

TEST_DB_URL = os.environ.get(
    "RECEIPT_HUB_TEST_DB_URL",
    "postgresql+asyncpg://postgres:clawhunt123@127.0.0.1:5433/receipt_hub_test",
)
MEDIA_ROOT = Path(tempfile.mkdtemp(prefix="receipt_verifier_media_"))
os.environ["DATABASE_URL"] = TEST_DB_URL
os.environ["MEDIA_ROOT"] = str(MEDIA_ROOT)

MAX_UPLOAD_BYTES = 52_428_800  # 50 MiB
BOUNDARY_START = "2025-12-31"
BOUNDARY_END = "2026-01-01"


def _db_parts() -> dict:
    url = make_url(TEST_DB_URL)
    return {
        "host": url.host or "127.0.0.1",
        "port": url.port or 5432,
        "user": url.username or "postgres",
        "password": url.password or "",
        "database": url.database or "receipt_hub_test",
    }


async def _recreate_database() -> None:
    parts = _db_parts()
    admin = await asyncpg.connect(
        host=parts["host"],
        port=parts["port"],
        user=parts["user"],
        password=parts["password"],
        database="postgres",
    )
    try:
        await admin.execute(
            f'DROP DATABASE IF EXISTS "{parts["database"]}" WITH (FORCE)'
        )
        await admin.execute(f'CREATE DATABASE "{parts["database"]}"')
    finally:
        await admin.close()


@pytest.fixture(scope="session", autouse=True)
def seeded_database() -> dict:
    """重建测试库 → alembic upgrade head → python -m app.seed。"""
    asyncio.run(_recreate_database())
    env = os.environ.copy()
    env["DATABASE_URL"] = TEST_DB_URL
    env["MEDIA_ROOT"] = str(MEDIA_ROOT)
    env["PYTHONPATH"] = str(API_DIR)

    migration = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=str(API_DIR),
        env=env,
        capture_output=True,
        text=True,
    )
    if migration.returncode != 0:
        raise RuntimeError(
            "alembic upgrade head failed:\n"
            + migration.stdout[-2000:]
            + migration.stderr[-2000:]
        )

    seeded = subprocess.run(
        [sys.executable, "-m", "app.seed"],
        cwd=str(API_DIR),
        env=env,
        capture_output=True,
        text=True,
    )
    if seeded.returncode != 0:
        raise RuntimeError(
            "python -m app.seed failed:\n"
            + seeded.stdout[-2000:]
            + seeded.stderr[-2000:]
        )
    yield {"alembic": migration.stdout, "seed": seeded.stdout}


@pytest_asyncio.fixture
async def client() -> httpx.AsyncClient:
    from app.main import app

    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://testserver",
        timeout=180.0,
    ) as async_client:
        yield async_client


def media_files() -> list[str]:
    if not MEDIA_ROOT.exists():
        return []
    return sorted(p.name for p in MEDIA_ROOT.iterdir() if p.is_file())


async def create_receipt(
    client: httpx.AsyncClient, title: str = "验证用报销单"
) -> dict:
    response = await client.post(
        "/api/receipts",
        json={
            "title": title,
            "reimburser_id": 1,
            "amount_cents": 12345,
            "expense_date": BOUNDARY_START,
            "status": "draft",
            "memo": "verifier-fixture",
        },
    )
    assert response.status_code == 201, response.text[:500]
    return response.json()


def multipart_prefix(
    filename: str = "凭证.pdf",
    field_name: str = "file",
    content_type: str = "application/octet-stream",
    boundary: str = "----ReceiptHubVerifierBoundary7MA4YWxkTrZu0gW",
) -> tuple[str, bytes, bytes]:
    head = (
        f'--{boundary}\r\n'
        f'Content-Disposition: form-data; name="{field_name}"; filename="{filename}"\r\n'
        f"Content-Type: {content_type}\r\n\r\n"
    ).encode("utf-8")
    tail = f"\r\n--{boundary}--\r\n".encode("utf-8")
    return boundary, head, tail


def chunked_multipart(
    filename: str = "凭证.pdf",
    size: int = 0,
    chunk_size: int = 1024 * 1024,
    byte: bytes = b"R",
):
    """返回 (content_type, async_generator)，httpx 会以 chunked 发送（无 Content-Length）。"""
    boundary, head, tail = multipart_prefix(filename)

    async def generate():
        yield head
        remaining = size
        while remaining > 0:
            piece = min(chunk_size, remaining)
            yield byte * piece
            remaining -= piece
        yield tail

    return f"multipart/form-data; boundary={boundary}", generate()


def normal_multipart(
    filename: str = "凭证.pdf",
    size: int = 0,
    byte: bytes = b"R",
) -> tuple[str, bytes]:
    boundary, head, tail = multipart_prefix(filename)
    return f"multipart/form-data; boundary={boundary}", head + byte * size + tail
