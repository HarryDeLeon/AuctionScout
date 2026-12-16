from app.research.sources.base import ComparableRecord
from app.research.valuation import build_valuation_from_comparables


def _comp(price: float, price_type: str, normalized: float | None = None):
    return ComparableRecord(
        source="test",
        title="Comparable item",
        price=price,
        currency="CAD",
        condition=None,
        url="https://example.com/item",
        image_url=None,
        listing_type="active_ask",
        similarity=0.8,
        price_type=price_type,
        normalized_price_cad=normalized,
    )


def test_valuation_prefers_completed_sales_for_used_market():
    comparables = [
        _comp(180.0, "used_asking"),
        _comp(170.0, "used_asking"),
        _comp(140.0, "completed_sale"),
        _comp(150.0, "completed_sale"),
    ]

    result = build_valuation_from_comparables(
        comparables=comparables,
        run_confidence=0.7,
        current_bid=100.0,
        buyers_premium_pct=0.17,
        tax_rate=0.12,
        shipping_estimate=40.0,
        target_margin_pct=0.3,
        expected_resale_costs=35.0,
        risk_allowance=25.0,
    )

    assert result.used_market is not None
    assert result.used_market.median == 145.0
    assert result.expected_resale_value == 145.0
    assert result.max_recommended_hammer_bid is not None


def test_valuation_falls_back_to_discounted_new_retail_when_no_used_or_sold():
    comparables = [
        _comp(200.0, "new_retail_asking"),
        _comp(220.0, "new_retail_asking"),
    ]

    result = build_valuation_from_comparables(
        comparables=comparables,
        run_confidence=0.52,
        current_bid=None,
        buyers_premium_pct=None,
        tax_rate=0.12,
        shipping_estimate=40.0,
        target_margin_pct=0.3,
        expected_resale_costs=35.0,
        risk_allowance=25.0,
    )

    assert result.new_retail is not None
    assert result.new_retail.median == 210.0
    assert result.expected_resale_value == 136.5


def test_valuation_flags_insufficient_evidence_when_sample_too_small():
    comparables = [_comp(120.0, "used_asking")]

    result = build_valuation_from_comparables(
        comparables=comparables,
        run_confidence=0.8,
        current_bid=80.0,
        buyers_premium_pct=0.17,
        tax_rate=0.12,
        shipping_estimate=40.0,
        target_margin_pct=0.3,
        expected_resale_costs=35.0,
        risk_allowance=25.0,
    )

    assert result.insufficient_evidence is True
    assert result.confidence_label == "Insufficient evidence"
