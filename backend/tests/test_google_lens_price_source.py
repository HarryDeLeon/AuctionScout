import asyncio
from pathlib import Path

import httpx
import pytest

from app.config import settings
from app.research.sources.base import SourceConfigurationError
from app.research.sources.google_lens_price_search import GoogleLensPriceSource


def test_backend_env_file_loads_from_any_working_directory(monkeypatch, tmp_path):
  from app.config import Settings
  import app.config as config_module

  assert Path(Settings.model_config["env_file"][1]) == Path(config_module.__file__).resolve().parent.parent / ".env"
  backend_dir = tmp_path / "backend"
  backend_dir.mkdir()
  backend_env = backend_dir / ".env"
  backend_env.write_text("SERPAPI_API_KEY=test-key\n", encoding="utf-8")
  monkeypatch.delenv("SERPAPI_API_KEY", raising=False)
  monkeypatch.chdir(tmp_path)
  monkeypatch.setitem(Settings.model_config, "env_file", (".env", backend_env))

  assert Settings().serpapi_api_key == "test-key"


def test_google_lens_parser_extracts_price_candidates():
    html = """
    <html>
      <body>
        <div>
          <a href="https://example.com/item-1">Milwaukee M18 Battery Pack</a>
          <span>CAD 129.99</span>
        </div>
        <div>
          <a href="https://example.com/item-2">Milwaukee Drill Combo</a>
          <span>US $89.00</span>
        </div>
        <div>
          <a href="https://www.google.com/some-internal-link">Ignore internal</a>
          <span>$99.99</span>
        </div>
      </body>
    </html>
    """

    source = GoogleLensPriceSource()
    comparables = source.parse_html(html, query="Milwaukee battery", max_items=10)

    assert len(comparables) == 2
    assert comparables[0].source == "google_lens"
    assert comparables[0].price == 129.99
    assert comparables[0].currency == "CAD"
    assert comparables[1].price == 89.0
    assert comparables[1].currency == "USD"


def test_google_lens_price_selection_avoids_installment_amount():
    text = "From $10.88/month financing. Now only CAD 279.99 in stock."
    price, currency = GoogleLensPriceSource._extract_price(text)

    assert price == 279.99
    assert currency == "CAD"


def test_google_lens_page_price_requires_structured_product_price():
    html = """
    <html>
      <head>
        <meta property="product:price:amount" content="279.99">
        <meta property="product:price:currency" content="USD">
      </head>
      <body>Other model CAD 499.99</body>
    </html>
    """

    price, currency = GoogleLensPriceSource._extract_price_from_page(html)
    assert price == 279.99
    assert currency == "USD"


def test_visual_matches_preserve_listing_price_and_image():
    data = {"visual_matches": [
      {"title": "Tool chest", "link": "https://shop.example/item", "thumbnail": "https://img.example/item.jpg",
       "price": {"value": "C$1,299.99", "extracted_value": 1299.99}},
      {"title": "Duplicate", "link": "https://shop.example/item", "price": {"value": "$10"}},
      {"title": "Unpriced", "link": "https://shop.example/other"},
    ]}
    results = GoogleLensPriceSource().parse_visual_matches(data, "tool chest")
    assert len(results) == 1
    assert results[0].price == 1299.99
    assert results[0].currency == "CAD"
    assert results[0].image_url == "https://img.example/item.jpg"
    assert results[0].url == "https://shop.example/item"


def test_structured_lens_search_retrieves_listing_prices(monkeypatch):
    monkeypatch.setattr(settings, "serpapi_api_key", "test-key")
    requested = []

    def handle(request):
      requested.append(request)
      if request.url.host == "serpapi.com":
        assert request.url.params["engine"] == "google_lens"
        assert request.url.params["type"] == "visual_matches"
        assert request.url.params["url"] == "https://images.example/lot.jpg"
        return httpx.Response(200, json={"visual_matches": [
          {"title": "Tool chest", "link": "https://shop.example/item", "thumbnail": "https://images.example/result.jpg"},
          {"title": "No price", "link": "https://shop.example/no-price"},
        ]})
      if request.url.path == "/item":
        return httpx.Response(200, text='<meta property="product:price:amount" content="275"><meta property="product:price:currency" content="CAD">')
      return httpx.Response(200, text="Other products $500")

    transport = httpx.MockTransport(handle)
    client_class = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: client_class(transport=transport, **kwargs))

    async def allow_public(_url):
      return True

    monkeypatch.setattr(GoogleLensPriceSource, "_is_public_listing_url", staticmethod(allow_public))
    results = asyncio.run(GoogleLensPriceSource().search("tool chest", True, "https://images.example/lot.jpg"))
    assert len(results) == 1
    assert results[0].price == 275
    assert results[0].image_url == "https://images.example/result.jpg"
    assert len(requested) == 3


def test_visual_match_listing_urls_reject_private_hosts():
    assert not asyncio.run(GoogleLensPriceSource._is_public_listing_url("http://127.0.0.1/admin"))
    assert not asyncio.run(GoogleLensPriceSource._is_public_listing_url("http://[::1]/admin"))


def test_lens_provider_failure_does_not_expose_api_key(monkeypatch):
    monkeypatch.setattr(settings, "serpapi_api_key", "secret-key")
    transport = httpx.MockTransport(lambda request: httpx.Response(401))
    client_class = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: client_class(transport=transport, **kwargs))
    with pytest.raises(RuntimeError, match="HTTP 401") as error:
      asyncio.run(GoogleLensPriceSource().search("tool chest", True, "https://images.example/lot.jpg"))
    assert "secret-key" not in str(error.value)


def test_direct_lens_without_results_explains_configuration(monkeypatch):
    monkeypatch.setattr(settings, "serpapi_api_key", None)
    transport = httpx.MockTransport(lambda request: httpx.Response(200, text="<html>Enable JavaScript</html>"))
    client_class = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: client_class(transport=transport, **kwargs))
    with pytest.raises(SourceConfigurationError, match="SERPAPI_API_KEY") as error:
      asyncio.run(GoogleLensPriceSource().search("tool chest", True, "https://images.example/lot.jpg"))
    assert "backend/.env" not in str(error.value)
