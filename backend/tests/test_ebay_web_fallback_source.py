from pathlib import Path

from app.research.sources.ebay_web_fallback import EbayWebFallbackSource


def test_ebay_web_fallback_parse_extracts_listings():
    html = (Path(__file__).parent / "fixtures" / "html" / "ebay_web_fallback_sample.html").read_text(encoding="utf-8")
    source = EbayWebFallbackSource()
    results = source.parse_html(html, query="milwaukee m12 battery", max_items=10)

    assert len(results) >= 1
    assert results[0].source == "ebay_web_fallback"
    assert "Milwaukee" in results[0].title
    assert "Battery" in results[0].title or "battery" in results[0].title.lower()
    assert results[0].price > 0
    assert results[0].url


def test_ebay_web_fallback_weighted_similarity_excludes_generic_tokens():
    """Verify improved similarity scoring that penalizes generic tokens."""
    source = EbayWebFallbackSource()

    # Query: Milwaukee M12 battery
    # Result 1: Milwaukee M12 Red Lithium Battery (should score high)
    sim1 = source._similarity("Milwaukee M12 battery", "Milwaukee M12 Red Lithium Battery CP1.5")

    # Result 2: Generic Battery Pack (should score low)
    sim2 = source._similarity("Milwaukee M12 battery", "Generic Battery Pack")

    # Result 3: Milwaukee Hole Saw (different product, should score low)
    sim3 = source._similarity("Milwaukee M12 battery", "Milwaukee Hole Saw Kit 7pc")

    # Specific result should score highest
    assert sim1 > 0.4, f"Expected sim1 > 0.4, got {sim1}"
    assert sim2 < 0.4, f"Expected sim2 < 0.4, got {sim2}"
    assert sim3 < 0.4, f"Expected sim3 < 0.4, got {sim3}"
    assert sim1 > sim2, f"Expected sim1 > sim2 ({sim1} vs {sim2})"
    assert sim1 > sim3, f"Expected sim1 > sim3 ({sim1} vs {sim3})"
