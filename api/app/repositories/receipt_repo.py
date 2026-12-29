"""报销单查询仓库：筛选、键集游标分页与导出。"""
from __future__ import annotations

import base64
import binascii
import json
from datetime import date
from typing import Any, Sequence

from sqlalchemy import Select, func, or_, select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..errors import api_error
from ..models import Receipt


def parse_iso_date(value: str | None, field_name: str) -> date | None:
    if value is None or value == "":
        return None
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise api_error(
            422,
            "invalid_date",
            f"{field_name} 日期格式应为 YYYY-MM-DD",
        )


def encode_cursor(expense_date: date, receipt_id: int) -> str:
    raw = json.dumps(
        {"d": expense_date.isoformat(), "i": receipt_id},
        separators=(",", ":"),
    ).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def decode_cursor(cursor: str | None) -> tuple[date, int] | None:
    if not cursor:
        return None
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        data = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")))
        return date.fromisoformat(data["d"]), int(data["i"])
    except (ValueError, KeyError, TypeError, binascii.Error):
        raise api_error(422, "invalid_cursor", "翻页游标无效")


def _common_conditions(
    *,
    q: str | None,
    status: str | None,
    reimburser_id: int | None,
    date_from: date | None,
    date_to: date | None,
) -> list[Any]:
    conditions: list[Any] = []
    if q:
        pattern = f"%{q}%"
        conditions.append(
            or_(
                Receipt.title.ilike(pattern),
                Receipt.code.ilike(pattern),
                Receipt.memo.ilike(pattern),
            )
        )
    if status:
        conditions.append(Receipt.status == status)
    if reimburser_id is not None:
        conditions.append(Receipt.reimburser_id == reimburser_id)
    # 第二套实现：两端都给出时用 SQL BETWEEN（等价于 >= 且 <=）
    if date_from is not None and date_to is not None:
        conditions.append(Receipt.expense_date.between(date_from, date_to))
    elif date_from is not None:
        conditions.append(Receipt.expense_date >= date_from)
    elif date_to is not None:
        conditions.append(Receipt.expense_date <= date_to)
    return conditions


def _apply_filters(
    stmt: Select[Any],
    *,
    q: str | None,
    status: str | None,
    reimburser_id: int | None,
    date_from: date | None,
    date_to: date | None,
) -> Select[Any]:
    conditions = _common_conditions(
        q=q,
        status=status,
        reimburser_id=reimburser_id,
        date_from=date_from,
        date_to=date_to,
    )
    if conditions:
        stmt = stmt.where(*conditions)
    return stmt


async def search(
    db: AsyncSession,
    *,
    q: str | None = None,
    status: str | None = None,
    reimburser_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    cursor: str | None = None,
    limit: int = 20,
) -> tuple[Sequence[Receipt], int, str | None]:
    conditions = _common_conditions(
        q=q,
        status=status,
        reimburser_id=reimburser_id,
        date_from=date_from,
        date_to=date_to,
    )
    count_stmt = select(func.count()).select_from(Receipt)
    if conditions:
        count_stmt = count_stmt.where(*conditions)
    total = int((await db.execute(count_stmt)).scalar_one())

    stmt = select(Receipt).options(
        selectinload(Receipt.reimburser),
        selectinload(Receipt.attachments),
    )
    stmt = _apply_filters(
        stmt,
        q=q,
        status=status,
        reimburser_id=reimburser_id,
        date_from=date_from,
        date_to=date_to,
    )
    decoded = decode_cursor(cursor)
    if decoded is not None:
        c_date, c_id = decoded
        stmt = stmt.where(
            tuple_(Receipt.expense_date, Receipt.id) < (c_date, c_id)
        )
    stmt = stmt.order_by(Receipt.expense_date.desc(), Receipt.id.desc()).limit(
        limit + 1
    )
    rows = list((await db.execute(stmt)).scalars().all())
    has_more = len(rows) > limit
    items = rows[:limit]
    next_cursor = (
        encode_cursor(items[-1].expense_date, items[-1].id) if has_more else None
    )
    return items, total, next_cursor


async def export_rows(
    db: AsyncSession,
    *,
    q: str | None = None,
    status: str | None = None,
    reimburser_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> Sequence[Receipt]:
    stmt = select(Receipt).options(selectinload(Receipt.reimburser))
    stmt = _apply_filters(
        stmt,
        q=q,
        status=status,
        reimburser_id=reimburser_id,
        date_from=date_from,
        date_to=date_to,
    )
    stmt = stmt.order_by(Receipt.expense_date.desc(), Receipt.id.desc())
    return list((await db.execute(stmt)).scalars().all())
