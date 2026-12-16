from app.research.price_normalizer import (
    PRICE_TYPE_COMPLETED_SALE,
    PRICE_TYPE_NEW_RETAIL,
    PRICE_TYPE_USED_ASKING,
    StaticFxRateProvider,
    classify_price_type,
    normalize_comparable_price,
)
from app.research.sources.base import ComparableRecord


def _comp(title: str, price: float, currency: str, listing_type: str = "active_ask", condition: str | None = None):
    return ComparableRecord(
        source="test",
        title=title,
        price=price,
        currency=currency,
        condition=condition,
        url="https://example.com/item",
        image_url=None,
        listing_type=listing_type,
        similarity=0.6,
    )


def test_classify_price_type_new_vs_used():
    new_item = _comp("Milwaukee NEW SDS-Max bit", 100.0, "CAD", listing_type="retail")
    used_item = _comp("Milwaukee SDS-Max bit", 80.0, "CAD", listing_type="active_ask", condition="Used")

    assert classify_price_type(new_item) == PRICE_TYPE_NEW_RETAIL
    assert classify_price_type(used_item) == PRICE_TYPE_USED_ASKING


def test_classify_price_type_completed_sale_from_listing_type():
    sold_item = _comp("Milwaukee SDS-Max bit", 75.0, "USD", listing_type="completed_sale")
    assert classify_price_type(sold_item) == PRICE_TYPE_COMPLETED_SALE


def test_normalize_converts_usd_to_cad_and_sets_provenance():
    provider = StaticFxRateProvider(usd_to_cad=1.35, source="unit-test")
    item = _comp("Milwaukee SDS-Max bit", 100.0, "USD", listing_type="retail")

    normalized = normalize_comparable_price(item, provider)

    assert normalized.original_price == 100.0
    assert normalized.original_currency == "USD"
    assert normalized.fx_rate == 1.35
    assert normalized.fx_rate_source == "unit-test"
    assert normalized.normalized_price_cad == 135.0
    assert normalized.price_type == PRICE_TYPE_NEW_RETAIL
    assert normalized.fx_rate_timestamp is not None
