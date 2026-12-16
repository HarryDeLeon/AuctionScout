from pathlib import Path

from app.research.sources.duckduckgo_price_search import DuckDuckGoPriceSource


def test_duckduckgo_price_parse_extracts_price_links():
    html = (Path(__file__).parent / "fixtures" / "html" / "duckduckgo_price_sample.html").read_text(encoding="utf-8")
    source = DuckDuckGoPriceSource()
    results = source.parse_html(html, query="milwaukee m12 battery", max_items=10)

    assert len(results) == 1
    assert results[0].source == "duckduckgo_price"
    assert results[0].price == 49.99
    assert results[0].currency == "CAD"
    assert results[0].url == "https://example.com/milwaukee-battery"


def test_duckduckgo_page_price_uses_structured_product_price():
        html = """
        <html>
            <head>
                <script type="application/ld+json">
                    {"@type":"Product","offers":{"@type":"Offer","price":"329.99","priceCurrency":"CAD"}}
                </script>
            </head>
            <body>
                <div>From $10.88/month financing available.</div>
                <div>Other model: CAD 999.99</div>
            </body>
        </html>
        """

        price, currency = DuckDuckGoPriceSource._extract_price_from_page(html)
        assert price == 329.99
        assert currency == "CAD"


def test_duckduckgo_page_price_ignores_unstructured_page_amounts():
        html = "<html><body>Current Price: CAD 329.99</body></html>"

        price, currency = DuckDuckGoPriceSource._extract_price_from_page(html)
        assert price is None
        assert currency == "CAD"


def test_duckduckgo_weighted_similarity_excludes_generic_tokens():
    """Verify improved similarity scoring that penalizes generic tokens."""
    source = DuckDuckGoPriceSource()

    # Query: Milwaukee M12 battery
    # Result 1: Milwaukee M12 Compact battery (should score high: has Milwaukee + M12)
    sim1 = source._similarity("Milwaukee M12 battery", "Milwaukee M12 Compact battery")

    # Result 2: Generic Battery Pack (should score low: only has battery, missing Milwaukee + M12)
    sim2 = source._similarity("Milwaukee M12 battery", "Generic Battery Pack")

    # Specific brands and model numbers should outweigh generic terms
    assert sim1 > 0.5, f"Expected sim1 > 0.5, got {sim1}"
    assert sim2 < 0.5, f"Expected sim2 < 0.5, got {sim2}"
    assert sim1 > sim2, f"Expected sim1 > sim2 ({sim1} vs {sim2})"
