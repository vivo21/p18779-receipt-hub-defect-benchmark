"""附件上传：按块读取、累计文件字节并强制 50MB 上限（参考实现）。"""
from __future__ import annotations

import hashlib
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..db import get_db
from ..deps import get_current_user
from ..errors import api_error
from ..models import Attachment, Receipt, User
from ..schemas import AttachmentOut

router = APIRouter(tags=["attachments"])

CHUNK_SIZE = 1024 * 1024  # 1 MiB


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
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Attachment:
    receipt = await db.get(Receipt, receipt_id)
    if receipt is None:
        raise api_error(404, "receipt_not_found", "报销单不存在")
    filename = (file.filename or "").strip()
    if not filename:
        raise api_error(422, "invalid_filename", "缺少文件名")

    settings.media_root.mkdir(parents=True, exist_ok=True)
    tmp_path = settings.media_root / f".upload-{uuid4().hex}.part"
    total = 0
    digest = hashlib.sha256()
    try:
        with open(tmp_path, "wb") as handle:
            while True:
                chunk = await file.read(CHUNK_SIZE)
                if not chunk:
                    break
                total += len(chunk)
                if total > settings.max_upload_bytes:
                    raise api_error(
                        413,
                        "file_too_large",
                        "文件大小超过 50MB 上限",
                    )
                digest.update(chunk)
                handle.write(chunk)
        if total == 0:
            raise api_error(422, "empty_file", "文件为空")
        suffix = Path(filename).suffix[:16]
        stored_name = f"{uuid4().hex}{suffix}"
        final_path = settings.media_root / stored_name
        tmp_path.replace(final_path)
        attachment = Attachment(
            receipt_id=receipt.id,
            filename=filename,
            stored_name=stored_name,
            size_bytes=total,
            sha256=digest.hexdigest(),
            content_type=file.content_type or "application/octet-stream",
        )
        db.add(attachment)
        await db.commit()
        await db.refresh(attachment)
        return attachment
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise
