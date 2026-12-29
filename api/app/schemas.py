"""Pydantic 请求/响应模型。"""
from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Status = Literal["draft", "submitted", "approved", "paid", "rejected"]


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    department: str


class ReceiptCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    reimburser_id: int
    amount_cents: int = Field(ge=0)
    expense_date: date
    status: Status = "draft"
    memo: str | None = None
    code: str | None = Field(default=None, max_length=32)


class ReceiptUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    reimburser_id: int | None = None
    amount_cents: int | None = Field(default=None, ge=0)
    expense_date: date | None = None
    status: Status | None = None
    memo: str | None = None


class ReceiptOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    title: str
    reimburser_id: int
    reimburser_name: str | None = None
    amount_cents: int
    expense_date: date
    status: str
    memo: str | None = None
    created_at: datetime | None = None


class ReceiptList(BaseModel):
    items: list[ReceiptOut]
    total: int
    next_cursor: str | None = None


class AttachmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    receipt_id: int
    filename: str
    stored_name: str
    size_bytes: int
    sha256: str
    content_type: str
    created_at: datetime | None = None
