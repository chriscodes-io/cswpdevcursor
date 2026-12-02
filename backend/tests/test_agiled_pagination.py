"""Agiled list calls must follow pages. per_page above 100 is clamped."""

import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agiled_client import AGILED_MAX_PAGE_SIZE, collect_pages  # noqa: E402


def _page(records, page, last_page):
    start = (page - 1) * AGILED_MAX_PAGE_SIZE
    batch = records[start : start + AGILED_MAX_PAGE_SIZE]
    return {
        "data": batch,
        "meta": {
            "current_page": page,
            "last_page": last_page,
            "per_page": AGILED_MAX_PAGE_SIZE,
            "total": len(records),
        },
    }


def test_collect_pages_walks_past_the_100_record_cap():
    records = [{"id": index} for index in range(250)]
    calls = []

    async def list_fn(page=1, per_page=100):
        calls.append((page, per_page))
        assert per_page == AGILED_MAX_PAGE_SIZE
        last_page = (len(records) + AGILED_MAX_PAGE_SIZE - 1) // AGILED_MAX_PAGE_SIZE
        return _page(records, page, last_page)

    collected = asyncio.run(collect_pages(list_fn, skip=0, limit=1000))

    assert [row["id"] for row in collected] == list(range(250))
    assert calls == [(1, 100), (2, 100), (3, 100)]


def test_collect_pages_honors_skip_and_limit_across_pages():
    records = [{"id": index} for index in range(250)]

    async def list_fn(page=1, per_page=100):
        last_page = 3
        return _page(records, page, last_page)

    collected = asyncio.run(collect_pages(list_fn, skip=150, limit=30))

    assert [row["id"] for row in collected] == list(range(150, 180))


def test_collect_pages_stops_on_a_short_page_without_last_page():
    calls = []

    async def list_fn(page=1, per_page=100):
        calls.append(page)
        if page == 1:
            return {"data": [{"id": 1}], "meta": {}}
        return {"data": [], "meta": {}}

    collected = asyncio.run(collect_pages(list_fn, skip=0, limit=1000))

    assert collected == [{"id": 1}]
    assert calls == [1]


def test_collect_pages_stops_at_max_pages_when_meta_is_missing():
    async def list_fn(page=1, per_page=100):
        return {"data": [{"id": page}] * AGILED_MAX_PAGE_SIZE}

    collected = asyncio.run(collect_pages(list_fn, skip=0, limit=1000, max_pages=2))

    assert len(collected) == AGILED_MAX_PAGE_SIZE * 2
