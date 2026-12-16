import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app import jobs
from app.jobs import _lot_is_active, _lot_matches_price_filters


def _lot(current_bid, opening_bid):
    return SimpleNamespace(current_bid=current_bid, opening_bid=opening_bid)


def test_matches_if_either_bid_or_quick_bid_is_in_range():
    lot = _lot(current_bid=150.0, opening_bid=100.0)
    assert _lot_matches_price_filters(lot, min_price=None, max_price=125.0)


def test_matches_if_current_bid_is_in_range():
    lot = _lot(current_bid=120.0, opening_bid=200.0)
    assert _lot_matches_price_filters(lot, min_price=110.0, max_price=130.0)


def test_no_match_when_neither_bid_nor_quick_bid_meets_range():
    lot = _lot(current_bid=150.0, opening_bid=140.0)
    assert not _lot_matches_price_filters(lot, min_price=None, max_price=125.0)


def test_lot_is_active_defaults_true_when_flag_missing():
    lot = _lot(current_bid=10.0, opening_bid=5.0)
    assert _lot_is_active(lot)


def test_lot_is_active_uses_adapter_flag():
    lot = SimpleNamespace(current_bid=10.0, opening_bid=5.0, is_active=False)
    assert not _lot_is_active(lot)


@pytest.mark.parametrize(
    ("fetched", "keywords", "expected_warning"),
    [
        ([], None, "No lots could be extracted"),
        ([SimpleNamespace(title="Example lot", description=None, current_bid=10.0, opening_bid=None)], "missing", "No lots matched your filters"),
    ],
)
def test_generic_adapter_preserves_empty_result_warning(monkeypatch, fetched, keywords, expected_warning):
    search = SimpleNamespace(
        url="https://www.bcauction.ca/example", max_items=10, min_price=None, max_price=None,
        keywords=keywords, price_sort_order="asc", warning=None,
    )
    db = SimpleNamespace(get=AsyncMock(return_value=search), commit=AsyncMock())
    context = AsyncMock()
    context.__aenter__.return_value = db
    adapter = SimpleNamespace(name="generic", fetch_lots=AsyncMock(return_value=fetched))
    monkeypatch.setattr(jobs, "SessionLocal", lambda: context)
    monkeypatch.setattr(jobs.registry, "resolve", lambda url: adapter)
    monkeypatch.setattr(jobs.event_bus, "publish", AsyncMock())

    asyncio.run(jobs.run_search(1))

    assert search.status == "done"
    assert expected_warning in search.warning
    assert "Using generic adapter for bcauction.ca" in search.warning
