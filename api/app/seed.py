"""固定种子数据：3 名报销人、90 条报销单（含跨年边界各 5 条）、20 个确定性 PNG 附件。

用法：`python -m app.seed`（需先 `alembic upgrade head`）。
全部数据为脚本合成，不含任何真实票据或个人信息。
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import random
import struct
import zlib
from datetime import date, timedelta

from sqlalchemy import text

from .config import settings
from .db import SessionLocal
from .models import Attachment, Receipt, User

SEED = 20261223
TOTAL_RECEIPTS = 90
TOTAL_ATTACHMENTS = 20
BOUNDARY_START = date(2025, 12, 31)
BOUNDARY_END = date(2026, 1, 1)

REIMBURSERS = [
    (1, "张敏", "产品部"),
    (2, "李强", "市场部"),
    (3, "王芳", "研发部"),
]
TITLES = ["办公用品报销", "差旅交通费", "客户招待费", "培训资料费", "设备维修费"]
STATUSES = ["draft", "submitted", "approved", "paid", "rejected"]


def make_png(index: int, width: int = 16, height: int = 16) -> bytes:
    """生成内容确定的 16x16 RGB PNG（逐字节确定，便于断言 sha256）。"""
    rows = []
    for y in range(height):
        row = bytearray([0])
        for x in range(width):
            row += bytes(
                (
                    (x * 7 + index * 13) % 256,
                    (y * 11 + index * 17) % 256,
                    ((x + y) * 5 + index * 3) % 256,
                )
            )
        rows.append(bytes(row))
    raw = b"".join(rows)

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )


def generate_receipts() -> list[dict]:
    rng = random.Random(SEED)
    receipts: list[dict] = []

    for i in range(5):
        receipts.append(
            {
                "title": f"跨年边界报销-2025-12-31-{i + 1}",
                "expense_date": BOUNDARY_START,
                "reimburser_id": (i % 3) + 1,
                "status": STATUSES[i % len(STATUSES)],
                "amount_cents": 10_000 + i * 137,
                "memo": "跨年边界样例-2025-12-31",
            }
        )
    for i in range(5):
        receipts.append(
            {
                "title": f"跨年边界报销-2026-01-01-{i + 1}",
                "expense_date": BOUNDARY_END,
                "reimburser_id": (i % 3) + 1,
                "status": STATUSES[(i + 1) % len(STATUSES)],
                "amount_cents": 20_000 + i * 149,
                "memo": "跨年边界样例-2026-01-01",
            }
        )

    start = date(2025, 11, 1)
    end = date(2026, 2, 28)
    span = (end - start).days
    for i in range(TOTAL_RECEIPTS - 10):
        while True:
            expense_date = start + timedelta(days=rng.randrange(span + 1))
            if expense_date not in (BOUNDARY_START, BOUNDARY_END):
                break
        receipts.append(
            {
                "title": f"{TITLES[i % len(TITLES)]}-{i + 1:03d}",
                "expense_date": expense_date,
                "reimburser_id": (i % 3) + 1,
                "status": STATUSES[(i + 2) % len(STATUSES)],
                "amount_cents": rng.randint(1_000, 500_000),
                "memo": f"合成样例-{i + 1:03d}",
            }
        )
    return receipts


async def seed() -> dict:
    settings.media_root.mkdir(parents=True, exist_ok=True)
    for existing in settings.media_root.iterdir():
        if existing.is_file():
            existing.unlink()

    async with SessionLocal() as db:
        await db.execute(
            text(
                "TRUNCATE TABLE attachments, receipts, users "
                "RESTART IDENTITY CASCADE"
            )
        )
        for user_id, name, department in REIMBURSERS:
            db.add(User(id=user_id, name=name, department=department))
        await db.flush()

        rows = generate_receipts()
        for index, row in enumerate(rows, start=1):
            db.add(
                Receipt(
                    code=f"R-{row['expense_date'].year}-{index:04d}",
                    title=row["title"],
                    reimburser_id=row["reimburser_id"],
                    amount_cents=row["amount_cents"],
                    expense_date=row["expense_date"],
                    status=row["status"],
                    memo=row["memo"],
                )
            )
        await db.flush()

        for index in range(1, TOTAL_ATTACHMENTS + 1):
            payload = make_png(index)
            stored_name = f"seed-att-{index:02d}.png"
            (settings.media_root / stored_name).write_bytes(payload)
            db.add(
                Attachment(
                    receipt_id=index,
                    filename=f"报销附件-{index:02d}.png",
                    stored_name=stored_name,
                    size_bytes=len(payload),
                    sha256=hashlib.sha256(payload).hexdigest(),
                    content_type="image/png",
                )
            )
        await db.commit()

        boundary_counts = {}
        for boundary in (BOUNDARY_START, BOUNDARY_END):
            count = (
                await db.execute(
                    text(
                        "SELECT count(*) FROM receipts WHERE expense_date = :d"
                    ),
                    {"d": boundary},
                )
            ).scalar_one()
            boundary_counts[boundary.isoformat()] = int(count)
        users_count = (await db.execute(text("SELECT count(*) FROM users"))).scalar_one()
        receipts_count = (
            await db.execute(text("SELECT count(*) FROM receipts"))
        ).scalar_one()
        attachments_count = (
            await db.execute(text("SELECT count(*) FROM attachments"))
        ).scalar_one()

    media_files = sorted(p.name for p in settings.media_root.iterdir() if p.is_file())
    return {
        "seed": SEED,
        "users": int(users_count),
        "receipts": int(receipts_count),
        "attachments": int(attachments_count),
        "boundary_counts": boundary_counts,
        "media_files": len(media_files),
        "media_root": str(settings.media_root),
        "first_attachment_sha256": hashlib.sha256(make_png(1)).hexdigest(),
    }


def main() -> None:
    summary = asyncio.run(seed())
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
