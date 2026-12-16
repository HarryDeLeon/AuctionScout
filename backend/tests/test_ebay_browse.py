import asyncio

from app.config import settings
from app.research.sources.ebay_browse import EbayBrowseSource


def test_ebay_browse_search_requests_fixed_price_listings_only(monkeypatch):
    calls = []

    class _Response:
        def raise_for_status(self):
            pass

        def json(self):
            return {"itemSummaries": []}

    class _Client:
        def __init__(self, **_kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            pass

        async def get(self, url, headers, params):
            calls.append((url, headers, params))
            return _Response()

    monkeypatch.setattr(settings, "ebay_access_token", "test-token")
    monkeypatch.setattr("app.research.sources.ebay_browse.httpx.AsyncClient", _Client)

    asyncio.run(EbayBrowseSource().search("Milwaukee 48-11-2401"))

    assert calls[0][2]["filter"] == "buyingOptions:{FIXED_PRICE}"
