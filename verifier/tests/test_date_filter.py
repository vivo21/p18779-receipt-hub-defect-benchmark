"""日期筛选 8 例：两端闭区间、跨年查询、非法日期 422、与其它筛选组合。"""
from __future__ import annotations

import pytest

from conftest import BOUNDARY_END, BOUNDARY_START

MARKER = "跨年边界报销"


@pytest.mark.asyncio
async def test_d1_date_from_is_inclusive(client):
    """date_from 当天必须命中：12-31 的 5 条都要返回。"""
    response = await client.get(
        "/api/receipts",
        params={
            "q": MARKER,
            "date_from": BOUNDARY_START,
            "date_to": "2026-01-05",
            "limit": 100,
        },
    )
    assert response.status_code == 200, response.text[:300]
    data = response.json()
    dates = [item["expense_date"] for item in data["items"]]
    assert dates.count(BOUNDARY_START) == 5, dates
    assert dates.count(BOUNDARY_END) == 5, dates
    assert data["total"] == 10


@pytest.mark.asyncio
async def test_d2_date_to_is_inclusive(client):
    """date_to 当天必须命中：12-31 作为结束日仍返回 5 条。"""
    response = await client.get(
        "/api/receipts",
        params={
            "q": MARKER,
            "date_from": "2025-12-25",
            "date_to": BOUNDARY_START,
            "limit": 100,
        },
    )
    assert response.status_code == 200, response.text[:300]
    data = response.json()
    dates = [item["expense_date"] for item in data["items"]]
    assert data["total"] == 5, dates
    assert dates == [BOUNDARY_START] * 5, dates


@pytest.mark.asyncio
async def test_d3_cross_year_range_includes_both_boundary_days(client):
    """跨年区间 2025-12-31 ~ 2026-01-01 两端各 5 条，共 10 条。"""
    response = await client.get(
        "/api/receipts",
        params={
            "q": MARKER,
            "date_from": BOUNDARY_START,
            "date_to": BOUNDARY_END,
            "limit": 100,
        },
    )
    assert response.status_code == 200, response.text[:300]
    data = response.json()
    dates = [item["expense_date"] for item in data["items"]]
    assert data["total"] == 10, dates
    assert dates.count(BOUNDARY_START) == 5
    assert dates.count(BOUNDARY_END) == 5


@pytest.mark.asyncio
async def test_d4_boundary_cross_year_with_status_filter(client):
    """跨年边界 + 状态筛选：approved 的边界单共 2 条。"""
    response = await client.get(
        "/api/receipts",
        params={
            "q": MARKER,
            "status": "approved",
            "date_from": BOUNDARY_START,
            "date_to": BOUNDARY_END,
            "limit": 100,
        },
    )
    assert response.status_code == 200, response.text[:300]
    data = response.json()
    assert data["total"] == 2, data
    assert len(data["items"]) == 2
    for item in data["items"]:
        assert item["status"] == "approved"
        assert item["expense_date"] in (BOUNDARY_START, BOUNDARY_END)


@pytest.mark.asyncio
async def test_d5_interior_range_returns_only_in_range(client):
    params = {
        "date_from": "2025-12-01",
        "date_to": "2025-12-20",
        "limit": 100,
    }
    response = await client.get("/api/receipts", params=params)
    assert response.status_code == 200, response.text[:300]
    data = response.json()
    assert data["total"] >= 1
    assert data["total"] == len(data["items"])
    for item in data["items"]:
        assert "2025-12-01" <= item["expense_date"] <= "2025-12-20"


@pytest.mark.asyncio
async def test_d6_missing_date_params_do_not_filter(client):
    response = await client.get("/api/receipts", params={"limit": 100})
    assert response.status_code == 200, response.text[:300]
    data = response.json()
    assert data["total"] >= 90
    assert len(data["items"]) == min(100, data["total"])


@pytest.mark.asyncio
async def test_d7_invalid_date_format_returns_422(client):
    response = await client.get(
        "/api/receipts", params={"date_from": "2025-13-99"}
    )
    assert response.status_code == 422, response.text[:300]
    detail = response.json().get("detail")
    assert isinstance(detail, dict)
    assert detail.get("code") == "invalid_date"


@pytest.mark.asyncio
async def test_d8_date_range_with_reimburser_filter(client):
    response = await client.get(
        "/api/receipts",
        params={
            "q": MARKER,
            "reimburser_id": 2,
            "date_from": "2025-12-30",
            "date_to": "2026-01-02",
            "limit": 100,
        },
    )
    assert response.status_code == 200, response.text[:300]
    data = response.json()
    expected = [
        item
        for item in data["items"]
        if item["reimburser_id"] == 2
        and item["expense_date"] in (BOUNDARY_START, BOUNDARY_END)
    ]
    assert data["total"] == 4, data
    assert len(data["items"]) == 4
    assert len(expected) == 4
    for item in data["items"]:
        assert item["reimburser_id"] == 2
        assert item["expense_date"] in (BOUNDARY_START, BOUNDARY_END)
