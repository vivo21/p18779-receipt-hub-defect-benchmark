"""报销单接口：列表/详情/增删改/导出。"""
from __future__ import annotations

import csv
import io
from uuid import uuid4

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..config import settings
from ..db import get_db
from ..deps import get_current_user
from ..errors import api_error
from ..models import Attachment, Receipt, User
from ..repositories import receipt_repo
from ..schemas import ReceiptCreate, ReceiptList, ReceiptOut, ReceiptUpdate

router = APIRouter(tags=["receipts"])


def _to_out(receipt: Receipt) -> ReceiptOut:
    reimburser = getattr(receipt, "reimburser", None)
    return ReceiptOut(
        id=receipt.id,
        code=receipt.code,
        title=receipt.title,
        reimburser_id=receipt.reimburser_id,
        reimburser_name=reimburser.name if reimburser is not None else None,
        amount_cents=receipt.amount_cents,
        expense_date=receipt.expense_date,
        status=receipt.status,
        memo=receipt.memo,
        created_at=receipt.created_at,
    )


def _parse_filters(
    date_from: str | None, date_to: str | None
) -> tuple:
    parsed_from = receipt_repo.parse_iso_date(date_from, "date_from")
    parsed_to = receipt_repo.parse_iso_date(date_to, "date_to")
    if parsed_from and parsed_to and parsed_from > parsed_to:
        raise api_error(422, "invalid_date_range", "开始日期不能晚于结束日期")
    return parsed_from, parsed_to


async def _load(db: AsyncSession, receipt_id: int) -> Receipt | None:
    stmt = (
        select(Receipt)
        .options(
            selectinload(Receipt.reimburser),
            selectinload(Receipt.attachments),
        )
        .where(Receipt.id == receipt_id)
    )
    return (await db.execute(stmt)).scalar_one_or_none()


@router.get("/receipts", response_model=ReceiptList)
async def list_receipts(
    q: str | None = None,
    status: str | None = None,
    reimburser_id: int | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    cursor: str | None = None,
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> ReceiptList:
    df, dt = _parse_filters(date_from, date_to)
    items, total, next_cursor = await receipt_repo.search(
        db,
        q=q,
        status=status,
        reimburser_id=reimburser_id,
        date_from=df,
        date_to=dt,
        cursor=cursor,
        limit=limit,
    )
    return ReceiptList(
        items=[_to_out(item) for item in items],
        total=total,
        next_cursor=next_cursor,
    )


@router.get("/receipts/export")
async def export_receipts(
    q: str | None = None,
    status: str | None = None,
    reimburser_id: int | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Response:
    df, dt = _parse_filters(date_from, date_to)
    rows = await receipt_repo.export_rows(
        db,
        q=q,
        status=status,
        reimburser_id=reimburser_id,
        date_from=df,
        date_to=dt,
    )
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(
        ["编号", "标题", "报销人", "金额(分)", "费用日期", "状态", "备注"]
    )
    for row in rows:
        writer.writerow(
            [
                row.code,
                row.title,
                row.reimburser.name if row.reimburser else "",
                row.amount_cents,
                row.expense_date.isoformat(),
                row.status,
                row.memo or "",
            ]
        )
    return Response(
        content=buffer.getvalue().encode("utf-8-sig"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="receipts.csv"'},
    )


@router.post("/receipts", response_model=ReceiptOut, status_code=201)
async def create_receipt(
    payload: ReceiptCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ReceiptOut:
    reimburser = await db.get(User, payload.reimburser_id)
    if reimburser is None:
        raise api_error(422, "invalid_reimburser", "报销人不存在")
    if payload.code:
        existing = (
            await db.execute(select(Receipt).where(Receipt.code == payload.code))
        ).scalar_one_or_none()
        if existing is not None:
            raise api_error(409, "duplicate_code", "报销单编号已存在")
    receipt = Receipt(
        code=payload.code or f"TMP-{uuid4().hex[:16]}",
        title=payload.title,
        reimburser_id=payload.reimburser_id,
        amount_cents=payload.amount_cents,
        expense_date=payload.expense_date,
        status=payload.status,
        memo=payload.memo,
    )
    db.add(receipt)
    await db.flush()
    if not payload.code:
        receipt.code = f"R-{receipt.expense_date.year}-{receipt.id:04d}"
    await db.commit()
    loaded = await _load(db, receipt.id)
    assert loaded is not None
    return _to_out(loaded)


@router.get("/receipts/{receipt_id}", response_model=ReceiptOut)
async def get_receipt(
    receipt_id: int, db: AsyncSession = Depends(get_db)
) -> ReceiptOut:
    receipt = await _load(db, receipt_id)
    if receipt is None:
        raise api_error(404, "receipt_not_found", "报销单不存在")
    return _to_out(receipt)


@router.patch("/receipts/{receipt_id}", response_model=ReceiptOut)
async def update_receipt(
    receipt_id: int,
    payload: ReceiptUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ReceiptOut:
    receipt = await _load(db, receipt_id)
    if receipt is None:
        raise api_error(404, "receipt_not_found", "报销单不存在")
    changes = payload.model_dump(exclude_unset=True)
    if "reimburser_id" in changes and changes["reimburser_id"] is not None:
        reimburser = await db.get(User, changes["reimburser_id"])
        if reimburser is None:
            raise api_error(422, "invalid_reimburser", "报销人不存在")
    for key, value in changes.items():
        setattr(receipt, key, value)
    await db.commit()
    loaded = await _load(db, receipt_id)
    assert loaded is not None
    return _to_out(loaded)


@router.delete("/receipts/{receipt_id}", status_code=204)
async def delete_receipt(
    receipt_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Response:
    receipt = await _load(db, receipt_id)
    if receipt is None:
        raise api_error(404, "receipt_not_found", "报销单不存在")
    for attachment in list(receipt.attachments):
        (settings.media_root / attachment.stored_name).unlink(missing_ok=True)
        await db.delete(attachment)
    await db.flush()
    await db.delete(receipt)
    await db.commit()
    return Response(status_code=204)
