"""既有功能回归 6 例：CRUD、排序、键集分页、状态更新、级联删除、CSV 导出日期过滤。"""
from __future__ import annotations

import csv
import io

import pytest

from conftest import MEDIA_ROOT, create_receipt, media_files, normal_multipart


@pytest.mark.asyncio
async def test_r1_create_read_update_receipt(client):
    receipt = await create_receipt(client, title="回归-CRUD")
    assert receipt["code"].startswith("R-2025-")
    assert receipt["reimburser_name"] == "张敏"
    fetched = (await client.get(f"/api/receipts/{receipt['id']}")).json()
    assert fetched["title"] == "回归-CRUD"
    assert fetched["amount_cents"] == 12345

    patched = await client.patch(
        f"/api/receipts/{receipt['id']}",
        json={
            "title": "回归-CRUD-已改",
            "amount_cents": 99900,
            "status": "approved",
        },
    )
    assert patched.status_code == 200, patched.text[:300]
    body = patched.json()
    assert body["title"] == "回归-CRUD-已改"
    assert body["amount_cents"] == 99900
    assert body["status"] == "approved"

    again = (await client.get(f"/api/receipts/{receipt['id']}")).json()
    assert again["title"] == "回归-CRUD-已改"
    assert again["status"] == "approved"


@pytest.mark.asyncio
async def test_r2_list_sort_order_and_total(client):
    response = await client.get(
        "/api/receipts", params={"q": "跨年边界报销", "limit": 100}
    )
    assert response.status_code == 200, response.text[:300]
    data = response.json()
    assert data["total"] == 10
    items = data["items"]
    assert len(items) == 10
    keys = [(item["expense_date"], item["id"]) for item in items]
    assert keys == sorted(keys, reverse=True), keys


@pytest.mark.asyncio
async def test_r3_cursor_pagination_has_no_duplicates_or_gaps(client):
    full = (
        await client.get("/api/receipts", params={"limit": 100})
    ).json()
    expected_ids = [item["id"] for item in full["items"]]
    assert full["total"] >= 90
    assert len(expected_ids) == full["total"]

    collected: list[int] = []
    cursor = None
    pages = 0
    while True:
        params = {"limit": 7}
        if cursor:
            params["cursor"] = cursor
        response = await client.get("/api/receipts", params=params)
        assert response.status_code == 200, response.text[:300]
        data = response.json()
        collected.extend(item["id"] for item in data["items"])
        pages += 1
        cursor = data["next_cursor"]
        if not cursor:
            break
        assert pages < 40

    assert len(collected) == len(set(collected)), "分页出现重复"
    assert collected == expected_ids
    assert pages == -(-full["total"] // 7)  # 每页 7 条，向上取整


@pytest.mark.asyncio
async def test_r4_patch_status_and_partial_update(client):
    receipt = await create_receipt(client, title="回归-状态流转")
    for status in ("submitted", "approved", "paid"):
        response = await client.patch(
            f"/api/receipts/{receipt['id']}", json={"status": status}
        )
        assert response.status_code == 200, response.text[:300]
        assert response.json()["status"] == status
    memo = await client.patch(
        f"/api/receipts/{receipt['id']}", json={"memo": "部分更新备注"}
    )
    assert memo.status_code == 200
    assert memo.json()["memo"] == "部分更新备注"
    assert memo.json()["status"] == "paid"

    missing = await client.patch("/api/receipts/999999", json={"title": "x"})
    assert missing.status_code == 404
    detail = missing.json().get("detail")
    assert isinstance(detail, dict) and detail.get("code") == "receipt_not_found"


@pytest.mark.asyncio
async def test_r5_delete_receipt_removes_attachment_row_and_file(client):
    receipt = await create_receipt(client, title="回归-级联删除")
    content_type, body = normal_multipart("级联删除-凭证.pdf", 2048)
    uploaded = await client.post(
        f"/api/receipts/{receipt['id']}/attachments",
        headers={"Content-Type": content_type},
        content=body,
    )
    assert uploaded.status_code == 201, uploaded.text[:300]
    stored_name = uploaded.json()["stored_name"]
    saved_path = MEDIA_ROOT / stored_name
    assert saved_path.exists()

    deleted = await client.delete(f"/api/receipts/{receipt['id']}")
    assert deleted.status_code == 204, deleted.text[:300]
    assert not saved_path.exists(), "删除报销单后附件文件仍在磁盘"
    assert stored_name not in media_files()
    assert (await client.get(f"/api/receipts/{receipt['id']}")).status_code == 404
    assert (
        await client.get(f"/api/receipts/{receipt['id']}/attachments")
    ).status_code == 404


@pytest.mark.asyncio
async def test_r6_export_csv_respects_date_filter(client):
    response = await client.get(
        "/api/receipts/export",
        params={"date_from": "2025-12-01", "date_to": "2025-12-20"},
    )
    assert response.status_code == 200, response.text[:300]
    assert response.headers["content-type"].startswith("text/csv")
    text = response.content.decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(text)))
    assert rows[0][0] == "编号"
    data_rows = rows[1:]
    assert len(data_rows) >= 1
    for row in data_rows:
        assert "2025-12-01" <= row[4] <= "2025-12-20", row
