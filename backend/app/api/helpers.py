from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import Comparable, Lot, ResearchRun, Search
from app.research.valuation import build_valuation_from_comparables
from app.schemas import ComparableOut, LotDetail, LotOut, ResearchRunOut, SearchDetail, SearchSummary, ValuationBandOut, ValuationOut


async def build_research_out(
    db: AsyncSession,
    run: ResearchRun,
    *,
    current_bid: float | None = None,
    buyers_premium_pct: float | None = None,
) -> ResearchRunOut:
    comps = (
        (await db.execute(select(Comparable).where(Comparable.research_run_id == run.id).order_by(Comparable.similarity.desc())))
        .scalars()
        .all()
    )
    valuation_calc = build_valuation_from_comparables(
        comparables=comps,
        run_confidence=run.confidence,
        current_bid=current_bid,
        buyers_premium_pct=buyers_premium_pct,
        tax_rate=settings.default_tax_rate,
        shipping_estimate=settings.default_shipping_estimate,
        target_margin_pct=settings.target_margin_pct,
        expected_resale_costs=settings.valuation_expected_resale_costs,
        risk_allowance=settings.valuation_risk_allowance,
    )

    def _map_band(band):
        if not band:
            return None
        return ValuationBandOut(low=band.low, high=band.high, median=band.median, sample_size=band.sample_size)

    valuation = ValuationOut(
        new_retail=_map_band(valuation_calc.new_retail),
        used_market=_map_band(valuation_calc.used_market),
        completed_sales=_map_band(valuation_calc.completed_sales),
        expected_resale_value=valuation_calc.expected_resale_value,
        max_total_acquisition_cost=valuation_calc.max_total_acquisition_cost,
        max_recommended_hammer_bid=valuation_calc.max_recommended_hammer_bid,
        confidence_label=valuation_calc.confidence_label,
        evidence_count=valuation_calc.evidence_count,
        insufficient_evidence=valuation_calc.insufficient_evidence,
        assumptions=valuation_calc.assumptions,
        current_bid_all_in_cost=valuation_calc.current_bid_all_in_cost,
        current_bid_margin_indicator=valuation_calc.current_bid_margin_indicator,
    )

    return ResearchRunOut(
        id=run.id,
        query_text=run.query_text,
        query_source=run.query_source,
        status=run.status,
        low=run.low,
        high=run.high,
        median=run.median,
        sample_size=run.sample_size,
        confidence=run.confidence,
        warning=run.warning,
        valuation=valuation,
        comparables=[
            ComparableOut(
                id=c.id,
                source=c.source,
                title=c.title,
                price=c.price,
                currency=c.currency,
                condition=c.condition,
                url=c.url,
                image_url=c.image_url,
                listing_type=c.listing_type,
                similarity=c.similarity,
                price_type=c.price_type,
                original_price=c.original_price,
                original_currency=c.original_currency,
                normalized_price_cad=c.normalized_price_cad,
                fx_rate=c.fx_rate,
                fx_rate_source=c.fx_rate_source,
                fx_rate_timestamp=c.fx_rate_timestamp,
                match_score=c.match_score,
                match_decision=c.match_decision,
                match_reasons=list(c.match_reasons or []),
                conflict_reasons=list(c.conflict_reasons or []),
                user_decision=c.user_decision,
                user_decision_note=c.user_decision_note,
                user_decision_at=c.user_decision_at,
            )
            for c in comps
        ],
    )


async def build_lot_out(db: AsyncSession, lot: Lot) -> LotOut:
    latest = (
        (
            await db.execute(
                select(ResearchRun).where(ResearchRun.lot_id == lot.id).order_by(ResearchRun.created_at.desc()).limit(1)
            )
        )
        .scalars()
        .first()
    )
    latest_out = (
        await build_research_out(db, latest, current_bid=lot.current_bid, buyers_premium_pct=lot.buyers_premium_pct)
        if latest
        else None
    )
    return LotOut(
        id=lot.id,
        lot_number=lot.lot_number,
        title=lot.title,
        description=lot.description,
        image_url=lot.image_url,
        current_bid=lot.current_bid,
        opening_bid=lot.opening_bid,
        estimate_low=lot.estimate_low,
        estimate_high=lot.estimate_high,
        currency=lot.currency,
        buyers_premium_pct=lot.buyers_premium_pct,
        ends_at=lot.ends_at,
        lot_url=lot.lot_url,
        confidence=lot.confidence,
        latest_research=latest_out,
    )


async def build_search_summary(search: Search) -> SearchSummary:
    return SearchSummary(
        id=search.id,
        name=search.name,
        url=search.url,
        site=search.site,
        status=search.status,
        progress_done=search.progress_done,
        progress_total=search.progress_total,
        price_sort_order=search.price_sort_order,
        include_sold_items=bool(search.include_sold_items),
        warning=search.warning,
        error=search.error,
        created_at=search.created_at.isoformat(),
        finished_at=search.finished_at.isoformat() if search.finished_at else None,
    )


async def build_search_detail(db: AsyncSession, search: Search) -> SearchDetail:
    lots = (
        (await db.execute(select(Lot).where(Lot.search_id == search.id).order_by(Lot.id.asc())))
        .scalars()
        .all()
    )
    lot_out = [await build_lot_out(db, lot) for lot in lots]
    summary = await build_search_summary(search)
    return SearchDetail(
        **summary.model_dump(),
        min_price=search.min_price,
        max_price=search.max_price,
        max_items=search.max_items,
        keywords=search.keywords,
        lots=lot_out,
    )


async def build_lot_detail(db: AsyncSession, lot: Lot) -> LotDetail:
    lot_out = await build_lot_out(db, lot)
    runs = (
        (await db.execute(select(ResearchRun).where(ResearchRun.lot_id == lot.id).order_by(ResearchRun.created_at.desc())))
        .scalars()
        .all()
    )
    run_out = [
        await build_research_out(db, run, current_bid=lot.current_bid, buyers_premium_pct=lot.buyers_premium_pct)
        for run in runs
    ]
    return LotDetail(**lot_out.model_dump(), research_runs=run_out)
