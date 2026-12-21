from __future__ import annotations

import re
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup

from app.adapters.helpers import parse_price
from app.research.retry import retry_with_backoff
from app.research.sources.base import ComparableRecord, SourceConfigurationError


class EbayWebFallbackSource:
    source_name = "ebay_web_fallback"
    base_url = "https://www.ebay.ca/sch/i.html"

    @staticmethod
    def _similarity(query: str, title: str) -> float:
        """
        Improved similarity scoring that penalizes generic tokens.
        Brand names and model numbers weighted higher than generic terms.
        """
        generic_tokens = {
            "battery",
            "tool",
            "pack",
            "set",
            "kit",
            "item",
            "product",
            "case",
            "bag",
            "new",
            "used",
        }

        query_tokens = {
            t
            for t in re.findall(r"[a-zA-Z0-9]+", query.lower())
            if len(t) > 2 and t not in generic_tokens
        }

        title_tokens = {
            t
            for t in re.findall(r"[a-zA-Z0-9]+", title.lower())
            if len(t) > 2 and t not in generic_tokens
        }

        if not query_tokens:
            return 0.4

        overlap = len(query_tokens & title_tokens) / len(query_tokens)
        return max(0.2, min(0.9, round(overlap, 3)))

    @staticmethod
    def _currency_from_price_text(price_text: str) -> str:
        normalized = price_text.upper()
        if "US $" in normalized or "USD" in normalized:
            return "USD"
        if "C $" in normalized or "CAD" in normalized:
            return "CAD"
        return "CAD"

    def parse_html(self, html: str, query: str, max_items: int = 12) -> list[ComparableRecord]:
        soup = BeautifulSoup(html, "html.parser")
        rows = soup.select(".s-item")
        comparables: list[ComparableRecord] = []
        for row in rows:
            if len(comparables) >= max_items:
                break
            title_el = row.select_one(".s-item__title")
            price_el = row.select_one(".s-item__price")
            link_el = row.select_one("a.s-item__link[href]")
            image_el = row.select_one(".s-item__image-img")
            if not title_el or not price_el or not link_el:
                continue
            title = title_el.get_text(" ", strip=True)
            if not title or "shop on ebay" in title.lower():
                continue
            price_text = price_el.get_text(" ", strip=True)
            price = parse_price(price_text)
            if price is None:
                continue
            comparables.append(
                ComparableRecord(
                    source="ebay_web_fallback",
                    title=title,
                    price=price,
                    currency=self._currency_from_price_text(price_text),
                    condition=None,
                    url=link_el.get("href", ""),
                    image_url=image_el.get("src") if image_el else None,
                    listing_type="active_ask",
                    similarity=self._similarity(query=query, title=title),
                )
            )
        return comparables

    @retry_with_backoff
    async def search(
        self,
        query: str,
        use_image: bool = False,
        image_url: str | None = None,
    ) -> list[ComparableRecord]:
        del use_image, image_url
        params = {
            "_nkw": query,
            "_sacat": "0",
            "LH_BIN": "1",
        }
        headers = {
            "User-Agent": "Mozilla/5.0 AuctionScout/1.0",
            "Accept-Language": "en-CA,en;q=0.9",
        }
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True, headers=headers) as client:
            try:
                response = await client.get(
                    f"{self.base_url}?_nkw={quote_plus(params['_nkw'])}&_sacat={params['_sacat']}&LH_BIN={params['LH_BIN']}"
                )
                response.raise_for_status()
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code == 403:
                    raise SourceConfigurationError(
                        "eBay HTML fallback blocked (HTTP 403). Configure EBAY_ACCESS_TOKEN for official eBay API access."
                    ) from exc
                raise
        return self.parse_html(response.text, query=query, max_items=12)
