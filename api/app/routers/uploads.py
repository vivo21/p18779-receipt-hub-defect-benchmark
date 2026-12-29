"""附件上传（初始版本：按 Content-Length 预检并截断，存在 chunked 绕过缺陷）。"""
from __future__ import annotations

import hashlib
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..db import get_db
from ..deps import get_current_user
from ..errors import api_error
from ..models import Attachment, Receipt, User
from ..schemas import AttachmentOut

router = APIRouter(tags=["attachments"])


@router.get("/receipts/{receipt_id}/attachments", response_model=list[AttachmentOut])
async def list_attachments(
    receipt_id: int, db: AsyncSession = Depends(get_db)
) -> list[Attachment]:
    receipt = await db.get(Receipt, receipt_id)
    if receipt is None:
        raise api_error(404, "receipt_not_found", "报销单不存在")
    rows = (
        await db.execute(
            select(Attachment)
            .where(Attachment.receipt_id == receipt_id)
            .order_by(Attachment.id)
        )
    ).scalars().all()
    return list(rows)


@router.post(
    "/receipts/{receipt_id}/attachments",
    response_model=AttachmentOut,
    status_code=201,
)
async def create_attachment(
    receipt_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Attachment:
    receipt = await db.get(Receipt, receipt_id)
    if receipt is None:
        raise api_error(404, "receipt_not_found", "报销单不存在")
    declared = request.headers.get("content-length")
    if declared is not None and int(declared) > settings.max_upload_bytes:
        raise api_error(413, "file_too_large", "文件大小超过 50MB 上限")

    form = await request.form()
    upload = form.get("file")
    if upload is None or isinstance(upload, str):
        raise api_error(422, "invalid_filename", "缺少文件名")
    filename = (upload.filename or "").strip()
    if not filename:
        raise api_error(422, "invalid_filename", "缺少文件名")

    raw = await upload.read()
    # 初始缺陷：把声明的 multipart Content-Length 当作文件大小并据此截断；
    # 无 Content-Length 的 chunked 请求被当作 0 字节，仍返回 201 并写入空的附件记录。
    data = raw[: int(declared)] if declared is not None else b""

    settings.media_root.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid4().hex}{Path(filename).suffix[:16]}"
    final_path = settings.media_root / stored_name
    final_path.write_bytes(data)
    attachment = Attachment(
        receipt_id=receipt.id,
        filename=filename,
        stored_name=stored_name,
        size_bytes=len(data),
        sha256=hashlib.sha256(data).hexdigest(),
        content_type=upload.content_type or "application/octet-stream",
    )
    db.add(attachment)
    await db.commit()
    await db.refresh(attachment)
    return attachment
