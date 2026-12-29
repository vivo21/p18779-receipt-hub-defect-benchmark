"""附件上传（第二套正确实现）：用 request.stream() 逐块解析 multipart 并累计真实文件字节。"""
from __future__ import annotations

import hashlib
import re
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

_FILENAME_RE = re.compile(r'filename="([^"]*)"')
_FILENAME_PLAIN_RE = re.compile(r"filename=([^;\r\n]+)")


def _extract_filename(headers_text: str) -> str:
    match = _FILENAME_RE.search(headers_text)
    if match:
        return match.group(1).strip()
    plain = _FILENAME_PLAIN_RE.search(headers_text)
    if plain:
        return plain.group(1).strip().strip('"')
    return ""


def _extract_content_type(headers_text: str) -> str:
    for line in headers_text.splitlines():
        if line.lower().startswith("content-type:"):
            return line.split(":", 1)[1].strip()
    return "application/octet-stream"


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
    content_type_header = request.headers.get("content-type", "")
    if "multipart/form-data" not in content_type_header.lower():
        raise api_error(422, "invalid_multipart", "请求不是 multipart/form-data")
    boundary = ""
    for part in content_type_header.split(";"):
        part = part.strip()
        if part.lower().startswith("boundary="):
            boundary = part.split("=", 1)[1].strip().strip('"')
            break
    if not boundary:
        raise api_error(422, "invalid_multipart", "缺少 multipart 边界")

    settings.media_root.mkdir(parents=True, exist_ok=True)
    tmp_path = settings.media_root / f".upload-{uuid4().hex}.part"
    boundary_bytes = boundary.encode("latin-1")
    delimiter = b"\r\n--" + boundary_bytes
    state = "preamble"
    buffer = b""
    filename = ""
    part_content_type = "application/octet-stream"
    headers_text = ""
    total = 0
    digest = hashlib.sha256()

    def accept(piece: bytes, handle) -> None:
        nonlocal total
        if not piece:
            return
        total += len(piece)
        if total > settings.max_upload_bytes:
            raise api_error(413, "file_too_large", "文件大小超过 50MB 上限")
        digest.update(piece)
        handle.write(piece)

    try:
        with open(tmp_path, "wb") as handle:
            async for chunk in request.stream():
                if not chunk:
                    continue
                buffer += chunk
                if state == "preamble":
                    marker = b"--" + boundary_bytes
                    index = buffer.find(marker)
                    if index == -1:
                        if len(buffer) > 65536:
                            buffer = buffer[-8192:]
                        continue
                    line_end = buffer.find(b"\r\n", index)
                    if line_end == -1:
                        continue
                    buffer = buffer[line_end + 2 :]
                    state = "headers"
                if state == "headers":
                    head_end = buffer.find(b"\r\n\r\n")
                    if head_end == -1:
                        continue
                    headers_text = buffer[:head_end].decode("utf-8", "replace")
                    buffer = buffer[head_end + 4 :]
                    filename = _extract_filename(headers_text)
                    part_content_type = _extract_content_type(headers_text)
                    state = "body"
                if state == "body":
                    while True:
                        index = buffer.find(delimiter)
                        if index == -1:
                            keep = len(delimiter) - 1
                            if len(buffer) > keep:
                                piece = buffer[:-keep]
                                buffer = buffer[-keep:]
                                accept(piece, handle)
                            break
                        accept(buffer[:index], handle)
                        buffer = buffer[index + len(delimiter) :]
                        state = "done"
                        break
                if state == "done":
                    break

        if state != "done":
            raise api_error(422, "invalid_multipart", "上传内容不完整")
        if not filename:
            raise api_error(422, "invalid_filename", "缺少文件名")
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
            content_type=part_content_type or "application/octet-stream",
        )
        db.add(attachment)
        await db.commit()
        await db.refresh(attachment)
        return attachment
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise
