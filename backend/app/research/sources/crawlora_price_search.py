from __future__ import annotations

import re
from urllib.parse import urlparse

import httpx

from app.research.retry import retry_with_backoff
from app.research.sources.base import ComparableRecord


class CrawloraPriceSource:
    base_url = "https://api.crawlora.net"
    source_name = "crawlora_price"

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key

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
    def _query_tokens(query: str) -> set[str]:
        stop = {"new", "with", "for", "the", "and", "price"}
        return {t for t in re.findall(r"[a-zA-Z0-9]+", query.lower()) if len(t) > 2 and t not in stop}

    @staticmethod
    def _category_or_nav_url(url: str) -> bool:
        parsed = urlparse(url)
        path = parsed.path.lower()
        query = parsed.query.lower()
        bad_path_markers = ["/search", "/s/", "/s?", "/collections/", "/category", "/categories"]
        if any(marker in path for marker in bad_path_markers):
            return True
        bad_query_markers = ["q=", "search=", "query="]
        return any(marker in query for marker in bad_query_markers)

    @staticmethod
    def _title_is_generic(title: str) -> bool:
        t = title.lower()
        generic_markers = ["shop", "results", "category", "deals", "products", "search"]
        return any(marker in t for marker in generic_markers)

    @staticmethod
    def _has_strong_query_match(query: str, title: str, url: str) -> bool:
        tokens = CrawloraPriceSource._query_tokens(query)
        haystack = f"{title} {url}".lower()
        matches = sum(1 for token in tokens if token in haystack)
        return matches >= 2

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

        if not candidates:
            return None, "CAD"

        candidates.sort(key=lambda item: (item[2], item[0], -item[3]), reverse=True)
        best_value, best_currency, _score, _pos = candidates[0]
        return best_value, best_currency

    @staticmethod
    def _extract_price(text: str) -> float | None:
        value, _currency = CrawloraPriceSource._select_best_price(text)
        return value

    @retry_with_backoff
    async def search(
        self,
        query: str,
        use_image: bool = False,
        image_url: str | None = None,
    ) -> list[ComparableRecord]:
        del use_image, image_url

        if not self.api_key:
            return []

        q = f"{query} price"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept-Language": "en-CA,en;q=0.9",
        }

        try:
            async with httpx.AsyncClient(timeout=20.0, headers=headers) as client:
                response = await client.get(
                    f"{self.base_url}/bing/search",
                    params={
                        "q": q,
                        "count": 15,
                        "api_key": self.api_key,
                    },
                )
                response.raise_for_status()
                data = response.json()
        except (httpx.HTTPError, ValueError) as e:
            # Graceful degradation if API fails
            return []

        results: list[ComparableRecord] = []
        try:
            search_results = data.get("data", {}).get("results", [])
        except (KeyError, TypeError):
            return []

        for item in search_results:
            if len(results) >= 12:
                break

            title = item.get("title", "").strip()
            url = item.get("url", "").strip()
            snippet = item.get("snippet", "").strip()

            if not title or not url:
                continue

            if self._category_or_nav_url(url):
                continue
            if self._title_is_generic(title):
                continue
            if not self._has_strong_query_match(q, title, url):
                continue

            price_text = f"{title} {snippet}"
            price = self._extract_price(price_text)

            if price is None:
                continue

            results.append(
                ComparableRecord(
                    source="crawlora_price",
                    title=title,
                    price=price,
                    currency=self._currency_from_text(price_text),
                    condition=None,
                    url=url,
                    image_url=None,
                    listing_type="retail",
                    similarity=self._weighted_similarity(query=q, title=title),
                )
            )

        return results
