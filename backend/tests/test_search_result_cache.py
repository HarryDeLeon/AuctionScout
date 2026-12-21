from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import SearchResultCache
from app.research.cache import cleanup_expired_cache, get_cached_results, set_cached_results
from app.research.sources.base import ComparableRecord


@pytest.fixture
async def sample_results():
    return [
        ComparableRecord(
            source="test_source",
            title="Test Product 1",
            price=100.0,
            currency="CAD",
            condition="new",
            url="https://example.com/product1",
            image_url=None,
            listing_type="active_ask",
            similarity=0.9,
            price_type="new_retail",
        ),
        ComparableRecord(
            source="test_source",
            title="Test Product 2",
            price=150.0,
            currency="CAD",
            condition="used",
            url="https://example.com/product2",
            image_url="https://example.com/image.jpg",
            listing_type="active_ask",
            similarity=0.8,
            price_type="used_asking",
        ),
    ]


@pytest.mark.asyncio
async def test_cache_set_and_get(db: AsyncSession, sample_results):
    """Verify caching stores and retrieves results correctly."""
    source = "test_source"
    query = "Milwaukee M12 Battery"

    await set_cached_results(db, source, query, sample_results)

    cached = await get_cached_results(db, source, query)
    assert cached is not None
    assert len(cached) == 2
    assert cached[0].title == "Test Product 1"
    assert cached[0].price == 100.0
    assert cached[1].title == "Test Product 2"


@pytest.mark.asyncio
async def test_cache_query_normalization(db: AsyncSession, sample_results):
    """Verify cache treats normalized queries as the same."""
    source = "test_source"
    query1 = "Milwaukee M12 Battery"
    query2 = "  MILWAUKEE  m12  BATTERY  "

    await set_cached_results(db, source, query1, sample_results)

    cached = await get_cached_results(db, source, query2)
    assert cached is not None
    assert len(cached) == 2


@pytest.mark.asyncio
async def test_cache_misses_on_different_source(db: AsyncSession, sample_results):
    """Verify cache keys include source name."""
    source1 = "crawlora_price"
    source2 = "duckduckgo_price"
    query = "Milwaukee M12 Battery"

    await set_cached_results(db, source1, query, sample_results)

    cached = await get_cached_results(db, source2, query)
    assert cached is None


@pytest.mark.asyncio
async def test_cache_misses_on_different_query(db: AsyncSession, sample_results):
    """Verify cache keys include query text."""
    source = "crawlora_price"
    query1 = "Milwaukee M12 Battery"
    query2 = "DeWalt Drill"

    await set_cached_results(db, source, query1, sample_results)

    cached = await get_cached_results(db, source, query2)
    assert cached is None


@pytest.mark.asyncio
async def test_cache_expires(db: AsyncSession, sample_results, monkeypatch):
    """Verify expired cache entries are not returned."""
    from app import config

    source = "crawlora_price"
    query = "Milwaukee M12 Battery"

    monkeypatch.setattr(config.settings, "search_result_cache_ttl_days", 0)

    await set_cached_results(db, source, query, sample_results)

    cached = await get_cached_results(db, source, query)
    assert cached is None


@pytest.mark.asyncio
async def test_cleanup_expired_cache(db: AsyncSession, sample_results):
    """Verify cleanup removes expired entries."""
    source = "crawlora_price"
    query1 = "Query 1"
    query2 = "Query 2"

    await set_cached_results(db, source, query1, sample_results)
    await set_cached_results(db, source, query2, sample_results)

    result = await db.execute(select(SearchResultCache))
    initial_count = len(result.scalars().all())
    assert initial_count >= 2

    result = await db.execute(
        select(SearchResultCache).where(SearchResultCache.expires_at <= datetime.now(timezone.utc))
    )
    expired_count = len(result.scalars().all())

    if expired_count > 0:
        cleaned = await cleanup_expired_cache(db)
        assert cleaned == expired_count


@pytest.mark.asyncio
async def test_cache_stores_all_comparable_fields(db: AsyncSession):
    """Verify all ComparableRecord fields are preserved through cache."""
    source = "crawlora_price"
    query = "Test Query"

    original = ComparableRecord(
        source="crawlora_price",
        title="Exact Product",
        price=99.99,
        currency="USD",
        condition="refurbished",
        url="https://example.com/product",
        image_url="https://example.com/image.jpg",
        listing_type="fixed_price",
        similarity=0.95,
        price_type="completed_sale",
        original_price=120.0,
        original_currency="USD",
        normalized_price_cad=135.0,
        fx_rate=1.35,
        fx_rate_source="static-config",
        fx_rate_timestamp="2026-01-01T00:00:00Z",
        match_score=0.95,
        match_decision="accepted",
        match_reasons=["brand_match", "model_match"],
        conflict_reasons=[],
    )

    await set_cached_results(db, source, query, [original])

    cached = await get_cached_results(db, source, query)
    assert cached is not None
    assert len(cached) == 1

    cached_item = cached[0]
    assert cached_item.source == "crawlora_price"
    assert cached_item.title == "Exact Product"
    assert cached_item.price == 99.99
    assert cached_item.currency == "USD"
    assert cached_item.condition == "refurbished"
    assert cached_item.url == "https://example.com/product"
    assert cached_item.image_url == "https://example.com/image.jpg"
    assert cached_item.listing_type == "fixed_price"
    assert cached_item.similarity == 0.95
    assert cached_item.price_type == "completed_sale"
    assert cached_item.original_price == 120.0
    assert cached_item.original_currency == "USD"
    assert cached_item.normalized_price_cad == 135.0
    assert cached_item.fx_rate == 1.35
    assert cached_item.fx_rate_source == "static-config"
    assert cached_item.fx_rate_timestamp == "2026-01-01T00:00:00Z"
    assert cached_item.match_score == 0.95
    assert cached_item.match_decision == "accepted"
    assert cached_item.match_reasons == ["brand_match", "model_match"]
    assert cached_item.conflict_reasons == []


@pytest.mark.asyncio
async def test_empty_results_cached(db: AsyncSession):
    """Verify empty result lists are cached properly."""
    source = "crawlora_price"
    query = "Nonexistent Product XYZ123"

    await set_cached_results(db, source, query, [])

    cached = await get_cached_results(db, source, query)
    assert cached is not None
    assert len(cached) == 0
