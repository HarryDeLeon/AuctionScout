from __future__ import annotations

import re
from urllib.parse import parse_qs, urlparse

import httpx
from bs4 import BeautifulSoup

from app.config import settings
from app.research.retry import retry_with_backoff
from app.research.sources.base import ComparableRecord, SourceConfigurationError
from app.research.sources.helpers import extract_structured_price


class BingPriceSource:
    """
    Retrieve comparable prices from Bing Search API.
    Requires BING_SEARCH_API_KEY in .env.
    Falls back to HTML parsing if API unavailable.
    """

    api_endpoint = "https://api.bing.microsoft.com/v7.0/search"
    fallback_base_url = "https://www.bing.com/search"

    @staticmethod
    def _category_or_nav_url(url: str) -> bool:
        """Filter out category pages, search results, and navigation."""
        parsed = urlparse(url)
        path = parsed.path.lower()
        query = parsed.query.lower()

        bad_path_markers = ["/search", "/s/", "/s?", "/collections", "/category", "/categories", "/shop"]
        if any(marker in path for marker in bad_path_markers):
            return True

        bad_query_markers = ["q=", "search=", "query=", "k="]
        return any(marker in query for marker in bad_query_markers)

    @staticmethod
    def _title_is_generic(title: str) -> bool:
        """Filter generic/non-product titles."""
        t = title.lower()
        generic_markers = ["shop", "results", "category", "deals", "products", "search", "how to"]
        return any(marker in t for marker in generic_markers)

    @staticmethod
    def _weighted_similarity(query: str, title: str) -> float:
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
    def _currency_from_text(text: str) -> str:
        upper = text.upper()
        if "USD" in upper or "US$" in upper or "US $" in upper:
            return "USD"
        if "CAD" in upper or "C$" in upper or "C $" in upper:
            return "CAD"
        return "CAD"

    @staticmethod
    def _select_best_price(text: str) -> tuple[float | None, str]:
        """Extract price from text with context-aware scoring."""
        patterns = [
            (r"(?:C\$|C \$|CAD)\s*(\d+(?:\.\d{1,2})?)", "CAD", True),
            (r"(?:US\$|US \$|USD)\s*(\d+(?:\.\d{1,2})?)", "USD", True),
            (r"\$\s*(\d+(?:\.\d{1,2})?)", "CAD", False),
        ]

        installment_markers = [
            "month",
            "monthly",
            "/mo",
            "bi-weekly",
            "weekly",
            "payment",
            "installment",
            "finance",
            "financing",
        ]
        price_cue_markers = ["price", "sale", "now", "only", "our price", "current"]

        candidates: list[tuple[float, str, int, int]] = []
        lowered = text.lower()
        for pattern, currency, explicit_currency in patterns:
            for match in re.finditer(pattern, text, flags=re.IGNORECASE):
                try:
                    value = float(match.group(1))
                except ValueError:
                    continue
                if value <= 1:
                    continue

                start = max(0, match.start() - 45)
                end = min(len(text), match.end() + 45)
                context = lowered[start:end]

                score = 0
                if explicit_currency:
                    score += 3
                if any(marker in context for marker in price_cue_markers):
                    score += 2
                if any(marker in context for marker in installment_markers):
                    score -= 6
                if value < 20:
                    score -= 2
                elif value <= 5000:
                    score += 1

                candidates.append((value, currency, score, match.start()))

        if candidates:
            best = max(candidates, key=lambda c: (c[2], -c[3]))
            return best[0], best[1]

        return None, "CAD"

    @staticmethod
    def _extract_price_from_page(html: str) -> tuple[float | None, str]:
        """Extract price from a full product page using structured data."""
        return extract_structured_price(html)

    @retry_with_backoff
    async def search(
        self,
        query: str,
        use_image: bool = False,
        image_url: str | None = None,
    ) -> list[ComparableRecord]:
        """Search Bing for price comparables."""
        del use_image, image_url

        if settings.bing_search_api_key:
            return await self._search_api(query)
        else:
            return await self._search_fallback(query)

    async def _search_api(self, query: str) -> list[ComparableRecord]:
        """Official Bing Search API (requires API key)."""
        headers = {
            "Ocp-Apim-Subscription-Key": settings.bing_search_api_key,
        }
        params = {
            "q": query,
            "count": "12",
            "mkt": "en-CA",
        }

        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.get(self.api_endpoint, headers=headers, params=params)
                response.raise_for_status()
                data = response.json()
        except httpx.HTTPError:
            return []

        results: list[ComparableRecord] = []
        for item in data.get("webPages", {}).get("value", []):
            snippet = item.get("snippet", "")
            url = item.get("url", "")
            title = item.get("name", "")

            if not title or not url or not snippet:
                continue
            if self._category_or_nav_url(url):
                continue
            if self._title_is_generic(title):
                continue

            price_text = f"{title} {snippet}"
            price, currency = self._select_best_price(price_text)
            if price is None:
                continue

            results.append(
                ComparableRecord(
                    source="bing_price",
                    title=title,
                    price=price,
                    currency=currency,
                    condition=None,
                    url=url,
                    image_url=None,
                    listing_type="retail",
                    similarity=self._weighted_similarity(query, title),
                )
            )

        return results[:12]

    async def _search_fallback(self, query: str) -> list[ComparableRecord]:
        """Fallback: web scrape Bing (slower, no API key required)."""
        from urllib.parse import quote_plus

        params = {
            "q": query,
        }
        headers = {
            "User-Agent": "Mozilla/5.0 AuctionScout/1.0",
            "Accept-Language": "en-CA,en;q=0.9",
        }

        try:
            async with httpx.AsyncClient(timeout=20.0, follow_redirects=True, headers=headers) as client:
                response = await client.get(f"{self.fallback_base_url}?q={quote_plus(query)}")
                response.raise_for_status()
        except httpx.HTTPError:
            return []

        return self.parse_html(response.text, query)

    def parse_html(self, html: str, query: str, max_items: int = 12) -> list[ComparableRecord]:
        """Parse Bing search results HTML."""
        soup = BeautifulSoup(html, "html.parser")
        results: list[ComparableRecord] = []

        for result in soup.select("li.b_algo"):
            if len(results) >= max_items:
                break

            link_el = result.select_one("h2 a")
            snippet_el = result.select_one(".b_caption p")

            if not link_el or not snippet_el:
                continue

            title = link_el.get_text(strip=True)
            url = link_el.get("href", "")
            snippet = snippet_el.get_text(" ", strip=True)

            if not title or not url:
                continue
            if self._category_or_nav_url(url):
                continue
            if self._title_is_generic(title):
                continue

            price_text = f"{title} {snippet}"
            price, currency = self._select_best_price(price_text)
            if price is None:
                continue

            results.append(
                ComparableRecord(
                    source="bing_price",
                    title=title,
                    price=price,
                    currency=currency,
                    condition=None,
                    url=url,
                    image_url=None,
                    listing_type="retail",
                    similarity=self._weighted_similarity(query, title),
                )
            )

        return results
