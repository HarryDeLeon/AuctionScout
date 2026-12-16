from pathlib import Path

from app.research.sources.bing_price_search import BingPriceSource


def test_bing_price_parse_extracts_price_links():
    html = (Path(__file__).parent / "fixtures" / "html" / "bing_price_sample.html").read_text(encoding="utf-8")
    source = BingPriceSource()
    results = source.parse_html(html, query="milwaukee m12 battery", max_items=10)

    assert len(results) == 2
    assert results[0].source == "bing_price"
    assert results[0].price == 49.99
    assert results[0].currency == "CAD"
    assert results[0].url == "https://example.com/milwaukee-battery"
    assert results[1].price == 35.50
    assert results[1].currency == "USD"


def test_bing_weighted_similarity_excludes_generic_tokens():
    source = BingPriceSource()
    # Query with generic term: "battery" should be ignored in similarity calculation
    # Result with matching specific terms should score high
    sim1 = source._weighted_similarity("Milwaukee M12 battery", "Milwaukee M12 Compact battery")
    sim2 = source._weighted_similarity("Milwaukee M12 battery", "Generic Battery Pack")

    # Both have "battery" but sim1 should be higher because it has Milwaukee + M12
    assert sim1 > sim2
    assert sim1 > 0.5
    assert sim2 < 0.5


def test_bing_filters_generic_titles():
    source = BingPriceSource()
    assert source._title_is_generic("Shop Milwaukee Products")
    assert source._title_is_generic("Search Results for Tools")
    assert not source._title_is_generic("Milwaukee M12 Drill Driver")


def test_bing_filters_category_urls():
    source = BingPriceSource()
    assert source._category_or_nav_url("https://example.com/search?q=battery")
    assert source._category_or_nav_url("https://amazon.com/s/battery")
    assert not source._category_or_nav_url("https://example.com/product/m12-battery")


def test_bing_price_extraction_selects_best_candidate():
    source = BingPriceSource()
    text = "From $10.88/month financing. Now only CAD 279.99 in stock."
    price, currency = source._select_best_price(text)

    assert price == 279.99
    assert currency == "CAD"


def test_bing_price_extraction_with_range():
    source = BingPriceSource()
    text = "Milwaukee batteries from $49.99 to $129.99"
    price, currency = source._select_best_price(text)

    # Should extract first price found (not ideal for ranges, but acceptable)
    assert price is not None
    assert currency == "CAD"
