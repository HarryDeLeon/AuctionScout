from __future__ import annotations

from dataclasses import dataclass
from statistics import median
from typing import Iterable

from app.services.pricing import all_in_cost, margin_indicator


@dataclass
class ValuationBand:
    low: float
    high: float
    median: float
    sample_size: int


@dataclass
class ValuationResult:
    new_retail: ValuationBand | None
    used_market: ValuationBand | None
    completed_sales: ValuationBand | None
    expected_resale_value: float | None
    max_total_acquisition_cost: float | None
    max_recommended_hammer_bid: float | None
    confidence_label: str
    evidence_count: int
    insufficient_evidence: bool
    assumptions: dict[str, float]
    current_bid_all_in_cost: float | None
    current_bid_margin_indicator: str


def _extract_prices(comparables: Iterable[object], price_type: str) -> list[float]:
    prices: list[float] = []
    for item in comparables:
        if getattr(item, "price_type", "unknown") != price_type:
            continue
        normalized = getattr(item, "normalized_price_cad", None)
        raw = getattr(item, "price", None)
        value = normalized if normalized is not None else raw
        if value is None or value <= 0:
            continue
        prices.append(float(value))
    return prices


def _band(prices: list[float]) -> ValuationBand | None:
    if not prices:
        return None
    ordered = sorted(prices)
    return ValuationBand(
        low=round(ordered[0], 2),
        high=round(ordered[-1], 2),
        median=round(float(median(ordered)), 2),
        sample_size=len(ordered),
    )


def _confidence_label(run_confidence: float, evidence_count: int, insufficient_evidence: bool) -> str:
    if insufficient_evidence:
        return "Insufficient evidence"
    if run_confidence >= 0.72 and evidence_count >= 4:
        return "High"
    if run_confidence >= 0.5 and evidence_count >= 3:
        return "Medium"
    return "Low"


def build_valuation_from_comparables(
    comparables: list[object],
    run_confidence: float,
    current_bid: float | None,
    buyers_premium_pct: float | None,
    tax_rate: float,
    shipping_estimate: float,
    target_margin_pct: float,
    expected_resale_costs: float,
    risk_allowance: float,
) -> ValuationResult:
    new_prices = _extract_prices(comparables, "new_retail_asking")
    used_prices = _extract_prices(comparables, "used_asking")
    sold_prices = _extract_prices(comparables, "completed_sale")

    new_band = _band(new_prices)
    sold_band = _band(sold_prices)
    used_band = _band(sold_prices if sold_prices else used_prices)

    if used_band:
        expected_resale_value = used_band.median
    elif new_band:
        # Conservative fallback when only retail asking evidence exists.
        expected_resale_value = round(new_band.median * 0.65, 2)
    else:
        expected_resale_value = None

    evidence_count = len(new_prices) + len(used_prices) + len(sold_prices)
    insufficient_evidence = expected_resale_value is None or evidence_count < 2

    max_total_acquisition_cost: float | None = None
    max_recommended_hammer_bid: float | None = None
    if expected_resale_value is not None:
        desired_margin = expected_resale_value * target_margin_pct
        max_total_acquisition_cost = round(
            expected_resale_value - desired_margin - expected_resale_costs - risk_allowance,
            2,
        )
        if max_total_acquisition_cost > 0:
            premium = buyers_premium_pct or 0.0
            multiplier = (1 + premium) * (1 + tax_rate)
            candidate = (max_total_acquisition_cost - shipping_estimate) / multiplier
            if candidate > 0:
                max_recommended_hammer_bid = round(candidate, 2)

    confidence_label = _confidence_label(run_confidence, evidence_count, insufficient_evidence)

    current_bid_all_in = all_in_cost(
        bid=current_bid,
        buyers_premium_pct=buyers_premium_pct,
        tax_rate=tax_rate,
        shipping_estimate=shipping_estimate,
    )
    market_low = used_band.low if used_band else None
    market_median = used_band.median if used_band else None
    current_margin_indicator = margin_indicator(
        all_in=current_bid_all_in,
        market_low=market_low,
        market_median=market_median,
        target_margin_pct=target_margin_pct,
    )

    assumptions = {
        "buyers_premium_pct": round(buyers_premium_pct or 0.0, 4),
        "tax_rate": round(tax_rate, 4),
        "shipping_estimate": round(shipping_estimate, 2),
        "target_margin_pct": round(target_margin_pct, 4),
        "expected_resale_costs": round(expected_resale_costs, 2),
        "risk_allowance": round(risk_allowance, 2),
    }

    return ValuationResult(
        new_retail=new_band,
        used_market=used_band,
        completed_sales=sold_band,
        expected_resale_value=expected_resale_value,
        max_total_acquisition_cost=max_total_acquisition_cost,
        max_recommended_hammer_bid=max_recommended_hammer_bid,
        confidence_label=confidence_label,
        evidence_count=evidence_count,
        insufficient_evidence=insufficient_evidence,
        assumptions=assumptions,
        current_bid_all_in_cost=current_bid_all_in,
        current_bid_margin_indicator=current_margin_indicator,
    )
