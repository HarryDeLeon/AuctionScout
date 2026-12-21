from __future__ import annotations

import hashlib
from dataclasses import asdict
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import SearchResultCache
from app.research.sources.base import ComparableRecord


def _hash_query(query: str) -> str:
    normalized = " ".join(query.lower().split())
    return hashlib.sha256(normalized.encode()).hexdigest()


async def get_cached_results(
    session: AsyncSession,
    source: str,
    query: str,
) -> list[ComparableRecord] | None:
    if not settings.enable_search_result_cache:
        return None

    query_hash = _hash_query(query)
    now = datetime.now(timezone.utc)

    result = await session.execute(
        select(SearchResultCache)
        .where(SearchResultCache.source == source)
        .where(SearchResultCache.query_hash == query_hash)
        .where(SearchResultCache.expires_at > now)
    )
    cache_entry = result.scalar_one_or_none()

    if not cache_entry:
        return None

    comparables = []
    for item_dict in cache_entry.cached_results:
        comparables.append(ComparableRecord(**item_dict))

    return comparables


async def set_cached_results(
    session: AsyncSession,
    source: str,
    query: str,
    results: list[ComparableRecord],
) -> None:
    if not settings.enable_search_result_cache:
        return

    query_hash = _hash_query(query)
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(days=settings.search_result_cache_ttl_days)

    cached_results_dicts = [asdict(result) for result in results]

    cache_entry = SearchResultCache(
        source=source,
        query_hash=query_hash,
        query_text=query,
        cached_results=cached_results_dicts,
        created_at=now,
        expires_at=expires_at,
    )

    session.add(cache_entry)
    await session.commit()


async def cleanup_expired_cache(session: AsyncSession) -> int:
    now = datetime.now(timezone.utc)
    result = await session.execute(
        delete(SearchResultCache).where(SearchResultCache.expires_at <= now)
    )
    await session.commit()
    return result.rowcount
