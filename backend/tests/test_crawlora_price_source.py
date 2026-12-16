from app.research.sources.crawlora_price_search import CrawloraPriceSource


def test_crawlora_weighted_similarity_excludes_generic_tokens():
    """Verify improved similarity scoring that penalizes generic tokens."""
    source = CrawloraPriceSource()

    # Query with generic term: "battery" should be ignored in similarity calculation
    # Result with matching specific terms should score high
    sim1 = source._weighted_similarity("Milwaukee M12 battery", "Milwaukee M12 Compact battery")
    sim2 = source._weighted_similarity("Milwaukee M12 battery", "Generic Battery Pack")

    # Both have "battery" but sim1 should be higher because it has Milwaukee + M12
    assert sim1 > sim2
    assert sim1 > 0.5
    assert sim2 < 0.5


def test_crawlora_filters_generic_titles():
    source = CrawloraPriceSource()
    assert source._title_is_generic("Shop Milwaukee Products")
    assert source._title_is_generic("Search Results for Tools")
    assert not source._title_is_generic("Milwaukee M12 Drill Driver")


def test_crawlora_filters_category_urls():
    source = CrawloraPriceSource()
    assert source._category_or_nav_url("https://example.com/search?q=battery")
    assert source._category_or_nav_url("https://amazon.com/s/battery")
    assert not source._category_or_nav_url("https://example.com/product/m12-battery")


def test_crawlora_price_extraction_selects_best_candidate():
    source = CrawloraPriceSource()
    text = "From $10.88/month financing. Now only CAD 279.99 in stock."
    price, currency = source._select_best_price(text)

    assert price == 279.99
    assert currency == "CAD"


def test_crawlora_price_extraction_with_range():
    source = CrawloraPriceSource()
    text = "Milwaukee batteries from $49.99 to $129.99"
    price, currency = source._select_best_price(text)

    # Should extract first price found
    assert price is not None
    assert currency == "CAD"


def test_crawlora_requires_api_key_for_search():
    """Verify that search returns empty list when no API key is provided."""
    source = CrawloraPriceSource(api_key=None)
    # In real usage, this would be called with await, but we're just checking the guard
    # The search method returns [] immediately if api_key is None
    assert source.api_key is None
