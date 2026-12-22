from __future__ import annotations

import logging
from urllib.parse import urlparse

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.research.aggregator import AggregateResult, aggregate
from app.research.cache import get_cached_results, set_cached_results
from app.research.debug import LensTracer
from app.research.identity import ProductIdentityExtractor
from app.research.matcher import ACCEPTED_DECISIONS, evaluate_match
from app.research.ocr_clues import OcrClueExtractor
from app.research.price_normalizer import (
    PRICE_TYPE_AUCTION_HAMMER,
    PRICE_TYPE_COMPLETED_SALE,
    PRICE_TYPE_MSRP,
    PRICE_TYPE_NEW_RETAIL,
    PRICE_TYPE_UNKNOWN,
    PRICE_TYPE_USED_ASKING,
    StaticFxRateProvider,
    normalize_comparable_price,
)
from app.research.query_builder import build_queries
from app.research.scoring import ScoringContext, score_comparable
from app.research.sources.base import ComparableRecord, SourceConfigurationError
from app.research.sources.crawlora_price_search import CrawloraPriceSource
from app.research.sources.duckduckgo_price_search import DuckDuckGoPriceSource
from app.research.sources.ebay_browse import EbayBrowseSource
from app.research.sources.ebay_web_fallback import EbayWebFallbackSource
from app.research.sources.google_lens_price_search import GoogleLensPriceSource

logger = logging.getLogger(__name__)


def _normalize_title(value: str) -> str:
    return " ".join(value.lower().split())


def _canonical_url(url: str) -> str:
    if not url:
        return ""
    parsed = urlparse(url)
    path = parsed.path.rstrip("/").lower()
    return f"{parsed.netloc.lower()}{path}"


def _dedupe_comparables(items: list[ComparableRecord]) -> list[ComparableRecord]:
    by_key: dict[str, ComparableRecord] = {}
    for item in items:
        canonical_url = _canonical_url(item.url)
        title_key = _normalize_title(item.title)
        price_key = f"{item.currency}:{round(item.price, 2)}"
        key = canonical_url or f"{title_key}|{price_key}"
        existing = by_key.get(key)
        if existing is None or item.similarity > existing.similarity:
            by_key[key] = item
    return list(by_key.values())


SOURCE_RELEVANCE_FLOOR = {
    "ebay_browse": 0.28,
    "ebay_web_fallback": 0.30,
    "crawlora_price": 0.35,
    "duckduckgo_price": 0.35,
    "google_lens": 0.38,
}


def _relevance_floor(item: ComparableRecord) -> float:
    return SOURCE_RELEVANCE_FLOOR.get(item.source, 0.33)


def _filter_low_relevance(items: list[ComparableRecord]) -> list[ComparableRecord]:
    return [item for item in items if item.similarity >= _relevance_floor(item)]


def _cohort_quality(items: list[ComparableRecord]) -> float:
    if not items:
        return 0.0
    ranked = sorted(items, key=lambda item: item.similarity, reverse=True)
    top = ranked[: min(5, len(ranked))]
    avg_similarity = sum(item.similarity for item in top) / len(top)
    sample_factor = min(1.0, len(items) / 4.0)
    return round(avg_similarity * sample_factor, 3)


def _fallback_guard(items: list[ComparableRecord], minimum_similarity: float = 0.30) -> list[ComparableRecord]:
    guarded = [item for item in items if item.similarity >= minimum_similarity]
    return guarded or items


def _prefer_image_results(text_items: list[ComparableRecord], image_items: list[ComparableRecord]) -> bool:
    if not image_items:
        return False
    text_quality = _cohort_quality(text_items)
    image_quality = _cohort_quality(image_items)
    # Prefer image cohort when it clearly outperforms text or text quality is weak.
    return image_quality >= text_quality + 0.05 or text_quality < 0.33


def _select_price_bucket(items: list[ComparableRecord]) -> tuple[list[ComparableRecord], str]:
    if not items:
        return items, PRICE_TYPE_UNKNOWN

    buckets: dict[str, list[ComparableRecord]] = {}
    for item in items:
        buckets.setdefault(item.price_type, []).append(item)

    priority = [
        PRICE_TYPE_COMPLETED_SALE,
        PRICE_TYPE_USED_ASKING,
        PRICE_TYPE_NEW_RETAIL,
        PRICE_TYPE_AUCTION_HAMMER,
        PRICE_TYPE_MSRP,
        PRICE_TYPE_UNKNOWN,
    ]
    for price_type in priority:
        bucket = buckets.get(price_type, [])
        if len(bucket) >= 2:
            return bucket, price_type

    if buckets:
        dominant = max(buckets.items(), key=lambda pair: len(pair[1]))
        return dominant[1], dominant[0]

    return items, PRICE_TYPE_UNKNOWN


class ResearchPipeline:
    def __init__(self) -> None:
        self.text_sources = [
            EbayBrowseSource(),
            EbayWebFallbackSource(),
            CrawloraPriceSource(api_key=settings.crawlora_api_key),
            DuckDuckGoPriceSource(),
        ]
        self.image_sources = [
            GoogleLensPriceSource(),
        ]
        self.ocr_extractor = OcrClueExtractor(
            timeout_seconds=settings.ocr_timeout_seconds,
            cache_ttl_seconds=settings.ocr_cache_ttl_seconds,
            cache_max_entries=settings.ocr_cache_max_entries,
            tesseract_cmd=settings.tesseract_cmd,
        )
        self.identity_extractor = ProductIdentityExtractor()
        self.fx_provider = StaticFxRateProvider(usd_to_cad=settings.usd_to_cad_rate, source=settings.fx_rate_source)

    async def run(
        self,
        title: str,
        description: str | None,
        query: str | None = None,
        use_image: bool = False,
        image_url: str | None = None,
        db: AsyncSession | None = None,
        include_sold_items: bool = False,
    ):
        ocr_clues: list[str] = []
        warnings: list[str] = []
        if settings.enable_ocr_clues and image_url:
            ocr_clues = await self.ocr_extractor.extract_clues(image_url)

        identity = self.identity_extractor.extract(title=title, description=description, clues=ocr_clues)
        identity_terms = identity.to_query_terms()

        if query and query.strip():
            research_queries, is_bulk = ([query.strip()], False)
            if ocr_clues:
                research_queries.append(" ".join([query.strip(), *ocr_clues[:4]]))
            if identity_terms:
                research_queries.append(" ".join([query.strip(), *identity_terms[:4]]))
        else:
            research_queries, is_bulk = build_queries(
                title=title,
                description=description,
                llm_enabled=settings.enable_llm_query_builder,
                extra_terms=ocr_clues,
                identity_terms=identity_terms,
            )
        deduped_queries: list[str] = []
        seen_queries: set[str] = set()
        for candidate in research_queries:
            norm = " ".join(candidate.lower().split())
            if not norm or norm in seen_queries:
                continue
            seen_queries.add(norm)
            deduped_queries.append(candidate)
        research_queries = deduped_queries or research_queries
        research_query = research_queries[0]

        text_comparables: list[ComparableRecord] = []
        scoring_context = ScoringContext(
            title=title,
            description=description,
            query=research_query,
            clues=ocr_clues,
            expected_brand=identity.brand,
            expected_part_number=identity.manufacturer_part_number,
            expected_upc=identity.upc,
            expected_shank_type=identity.shank_type,
        )

        if ocr_clues:
            warnings.append("OCR clues applied for query expansion.")

        for source in self.text_sources:
            try:
                source_name = source.source_name
                for one_query in research_queries:
                    items = None
                    if db:
                        items = await get_cached_results(db, source_name, one_query)

                    if items is None:
                        search_kwargs = {"use_image": use_image, "image_url": image_url}
                        if hasattr(source, 'search') and 'include_sold' in source.search.__code__.co_varnames:
                            search_kwargs["include_sold"] = include_sold_items
                        items = await source.search(one_query, **search_kwargs)
                        if db and items:
                            await set_cached_results(db, source_name, one_query, items)

                    for item in items:
                        normalize_comparable_price(item, self.fx_provider)
                        item.similarity = score_comparable(scoring_context, item)
                        outcome = evaluate_match(identity=identity, comparable=item, score_0_to_1=item.similarity, query=one_query)
                        item.match_score = outcome.score
                        item.match_decision = outcome.decision
                        item.match_reasons = outcome.reasons
                        item.conflict_reasons = outcome.conflict_reasons
                    text_comparables.extend(items)
            except SourceConfigurationError as exc:
                warnings.append(str(exc))
            except Exception as exc:  # noqa: BLE001
                warnings.append(f"{source.__class__.__name__} failed: {exc}")

        text_raw = _dedupe_comparables(text_comparables)
        text_comparables = _filter_low_relevance(text_raw)
        text_aggregate: AggregateResult = aggregate(text_comparables or text_raw)
        text_quality = _cohort_quality(text_comparables or text_raw)

        should_auto_recheck = (
            settings.enable_auto_image_recheck
            and bool(image_url)
            and text_aggregate.confidence < settings.auto_image_recheck_confidence_threshold
            and text_quality < 0.6
            and len(text_comparables) < 6
        )
        should_use_image = bool(image_url) and (use_image or should_auto_recheck)

        if use_image and not image_url:
            warnings.append("Image recheck requested, but this lot has no image URL.")

        image_comparables: list[ComparableRecord] = []
        tracer: LensTracer | None = None

        if should_use_image:
            tracer = LensTracer(title)
            for source in self.image_sources:
                try:
                    search_kwargs = {"use_image": True, "image_url": image_url, "tracer": tracer}
                    items = await source.search(research_query, **search_kwargs)
                    tracer.trace("scoring_stage", detail="pipeline_matching", count=len(items))

                    for item in items:
                        normalize_comparable_price(item, self.fx_provider)
                        item.similarity = score_comparable(scoring_context, item)
                        outcome = evaluate_match(
                            identity=identity,
                            comparable=item,
                            score_0_to_1=item.similarity,
                            query=research_query,
                        )
                        item.match_score = outcome.score
                        item.match_decision = outcome.decision
                        item.match_reasons = outcome.reasons
                        item.conflict_reasons = outcome.conflict_reasons
                    image_comparables.extend(items)
                except SourceConfigurationError as exc:
                    warnings.append(str(exc))
                    tracer.trace("error", source="image_search", error=str(exc))
                except Exception as exc:  # noqa: BLE001
                    warnings.append(f"{source.__class__.__name__} failed: {exc}")
                    tracer.trace("error", source="image_search", error=str(exc))

            image_raw = _dedupe_comparables(image_comparables)
            tracer.trace("scoring_stage", detail="after_dedup", count=len(image_raw))

            image_comparables = _filter_low_relevance(image_raw)
            tracer.trace("scoring_stage", detail="after_relevance_filter", count=len(image_comparables))

            if should_auto_recheck and image_comparables:
                warnings.append("Auto image recheck applied due to low text-search confidence.")

            if tracer.enabled:
                tracer.dump()
        else:
            image_raw = []

        text_for_quality = text_comparables or text_raw
        image_for_quality = image_comparables or image_raw

        if _prefer_image_results(text_for_quality, image_for_quality):
            comparables = image_comparables or _fallback_guard(image_raw)
            warnings.append("Using image-search comparables because they matched more closely than text results.")
        else:
            comparables = text_comparables or _fallback_guard(text_raw)

        comparables = _dedupe_comparables(comparables)

        accepted = [item for item in comparables if item.match_decision in ACCEPTED_DECISIONS]
        if not accepted and comparables:
            warnings.append("No strong comparables passed deterministic conflict checks; confidence is reduced.")

        aggregate_input, selected_price_type = _select_price_bucket(accepted or comparables)
        aggregate_result: AggregateResult = aggregate(aggregate_input)
        if aggregate_input:
            warnings.append(f"Aggregate uses {selected_price_type} prices normalized to CAD.")
        if is_bulk:
            warnings.append("Bulk-lot detected; pricing confidence is reduced.")
            aggregate_result.confidence = min(aggregate_result.confidence, 0.35)
        return research_query, comparables, aggregate_result, "; ".join(warnings) if warnings else None
