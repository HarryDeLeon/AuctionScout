from __future__ import annotations

import asyncio
import ipaddress
import logging
import re
import socket
from urllib.parse import unquote, urlparse

import httpx
from bs4 import BeautifulSoup

from app.config import settings
from app.research.debug import LensTracer
from app.research.retry import retry_with_backoff
from app.research.sources.base import ComparableRecord, SourceConfigurationError
from app.research.sources.helpers import extract_structured_price

logger = logging.getLogger(__name__)


class GoogleLensPriceSource:
    """Retrieve priced Google Lens visual matches through SerpApi or the direct fallback."""

    source_name = "google_lens"
    endpoint = "https://lens.google.com/uploadbyurl"
    structured_endpoint = "https://serpapi.com/search.json"

    def parse_visual_matches(self, data: dict, query: str, max_items: int = 8) -> list[ComparableRecord]:
        results: list[ComparableRecord] = []
        seen: set[str] = set()
        matches = data.get("visual_matches")
        if not isinstance(matches, list):
            return results
        for match in matches:
            if not isinstance(match, dict):
                continue
            url = match.get("link")
            title = match.get("title")
            price_data = match.get("price")
            if not isinstance(url, str) or not url.startswith(("https://", "http://")) or url in seen:
                continue
            if not isinstance(title, str) or not title.strip() or not isinstance(price_data, dict):
                continue
            price_text = price_data.get("value")
            price, currency = self._extract_price(price_text) if isinstance(price_text, str) else (None, "CAD")
            if price is None or price > 25000:
                continue
            thumbnail = match.get("thumbnail")
            results.append(ComparableRecord(
                source="google_lens", title=title.strip(), price=price, currency=currency,
                condition=None, url=url, image_url=thumbnail if isinstance(thumbnail, str) else None,
                listing_type="visual_match", similarity=self._similarity(query, title),
            ))
            seen.add(url)
            if len(results) >= max_items:
                break
        return results

    @staticmethod
    async def _is_public_listing_url(url: str) -> bool:
        try:
            parsed = urlparse(url)
            if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
                return False
            port = parsed.port or (443 if parsed.scheme == "https" else 80)
            if port not in {80, 443}:
                return False
            addresses = await asyncio.to_thread(socket.getaddrinfo, parsed.hostname, port, type=socket.SOCK_STREAM)
            return bool(addresses) and all(ipaddress.ip_address(address[4][0]).is_global for address in addresses)
        except (OSError, ValueError):
            return False

    async def _priced_visual_matches(
        self, client: httpx.AsyncClient, data: dict, query: str, max_items: int = 8
    ) -> list[ComparableRecord]:
        results = self.parse_visual_matches(data, query, max_items)
        seen = {item.url for item in results}
        matches = data.get("visual_matches")
        if not isinstance(matches, list):
            return results
        for match in matches[:12]:
            if len(results) >= max_items:
                break
            if not isinstance(match, dict):
                continue
            url, title = match.get("link"), match.get("title")
            if not isinstance(url, str) or url in seen or not isinstance(title, str) or not title.strip():
                continue
            seen.add(url)
            if not await self._is_public_listing_url(url):
                continue
            try:
                response = await client.get(url, timeout=5.0, follow_redirects=False)
                response.raise_for_status()
            except httpx.HTTPError:
                continue
            price, currency = self._extract_price_from_page(response.text)
            if price is None or price > 25000:
                continue
            thumbnail = match.get("thumbnail")
            results.append(ComparableRecord(
                source="google_lens", title=title.strip(), price=price, currency=currency,
                condition=None, url=url, image_url=thumbnail if isinstance(thumbnail, str) else None,
                listing_type="visual_match", similarity=self._similarity(query, title),
            ))
        return results

    @staticmethod
    def _select_best_price(text: str) -> tuple[float | None, str]:
        patterns = [
            (r"(?:C\$|C \$|CAD)\s*([\d,]+(?:\.\d{1,2})?)", "CAD", True),
            (r"(?:US\$|US \$|USD)\s*([\d,]+(?:\.\d{1,2})?)", "USD", True),
            (r"\$\s*([\d,]+(?:\.\d{1,2})?)", "CAD", False),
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

        lowered = text.lower()
        candidates: list[tuple[float, str, int, int]] = []
        for pattern, currency, explicit_currency in patterns:
            for match in re.finditer(pattern, text, flags=re.IGNORECASE):
                try:
                    value = float(match.group(1).replace(",", ""))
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

                # Additional scoring for image-based context
                # Look for product-related keywords that might indicate a valid price
                product_indicators = ["item", "product", "for sale", "sold", "listing", "buy now"]
                if any(indicator in context for indicator in product_indicators):
                    score += 1

                candidates.append((value, currency, score, match.start()))

        if not candidates:
            return None, "CAD"

        candidates.sort(key=lambda item: (item[2], item[0], -item[3]), reverse=True)
        best_value, best_currency, _score, _pos = candidates[0]
        return best_value, best_currency

    @staticmethod
    def _extract_price_from_image_context(text: str) -> tuple[float | None, str]:
        """
        Enhanced price extraction specifically for image search contexts.
        Looks for more sophisticated patterns that might appear in Google Lens results.
        """
        # Look for price ranges or special formats that are common in image searches
        range_patterns = [
            r"from\s+(?:C\$|US\$|\$)\s*([\d,]+(?:\.\d{1,2})?)",
            r"(?:C\$|US\$|\$)\s*([\d,]+(?:\.\d{1,2})?)\s+to\s+(?:C\$|US\$|\$)\s*([\d,]+(?:\.\d{1,2})?)",
            r"as low as\s+(?:C\$|US\$|\$)\s*([\d,]+(?:\.\d{1,2})?)",
        ]
        
        for pattern in range_patterns:
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if match:
                # Return the first price found
                try:
                    value = float(match.group(1).replace(",", ""))
                    currency = "CAD"  # Default to CAD
                    if "us$" in text.lower() or "usd" in text.lower():
                        currency = "USD"
                    elif "cad" in text.lower():
                        currency = "CAD"
                    return value, currency
                except (ValueError, IndexError):
                    continue
        
        # Fall back to regular price extraction
        return GoogleLensPriceSource._select_best_price(text)

    @staticmethod
    def _extract_price(text: str) -> tuple[float | None, str]:
        return GoogleLensPriceSource._select_best_price(text)

    @staticmethod
    def _similarity(query: str, title: str) -> float:
        query_tokens = {t for t in re.findall(r"[a-zA-Z0-9]+", query.lower()) if len(t) > 2}
        title_tokens = {t for t in re.findall(r"[a-zA-Z0-9]+", title.lower()) if len(t) > 2}
        if not query_tokens:
            return 0.5
        overlap = len(query_tokens & title_tokens) / len(query_tokens)
        return max(0.3, min(0.9, round(overlap + 0.1, 3)))

    @staticmethod
    def _extract_target_url(href: str) -> str | None:
        if not href:
            return None
        if href.startswith("//"):
            href = f"https:{href}"
        if href.startswith("/"):
            return None
        if href.startswith("http"):
            parsed = urlparse(href)
            if "google." in parsed.netloc or parsed.netloc.endswith("gstatic.com"):
                return None
            return href

        if "imgurl=" in href:
            parts = href.split("imgurl=", 1)
            if len(parts) == 2:
                return unquote(parts[1].split("&", 1)[0])

        # Additional logic for image search result URLs that might be encoded or shortened
        if "url?" in href and "q=" in href:
            # Extract URL from Google's redirect format
            try:
                import urllib.parse
                parsed_url = urllib.parse.urlparse(href)
                params = urllib.parse.parse_qs(parsed_url.query)
                if 'q' in params:
                    return params['q'][0]
            except Exception:
                pass

        return None

    @staticmethod
    def _extract_price_from_page(html: str) -> tuple[float | None, str]:
        return extract_structured_price(html)

    def _extract_candidates(self, html: str, max_items: int = 12) -> list[tuple[str, str, str]]:
        soup = BeautifulSoup(html, "html.parser")
        result: list[tuple[str, str, str]] = []
        seen_urls: set[str] = set()

        for link in soup.select("a[href]"):
            href = link.get("href", "")
            target_url = self._extract_target_url(href)
            if not target_url or target_url in seen_urls:
                continue
            title = link.get_text(" ", strip=True) or "Image result"
            parent_text = link.parent.get_text(" ", strip=True) if link.parent else ""
            context_text = " ".join(part for part in [title, parent_text] if part).strip()
            if len(context_text) < 8:
                continue
            result.append((title, target_url, context_text))
            seen_urls.add(target_url)
            if len(result) >= max_items:
                break

        return result

    def parse_html(self, html: str, query: str, max_items: int = 8) -> list[ComparableRecord]:
        soup = BeautifulSoup(html, "html.parser")
        result: list[ComparableRecord] = []
        seen_urls: set[str] = set()

        for link in soup.select("a[href]"):
            href = link.get("href", "")
            target_url = self._extract_target_url(href)
            if not target_url or target_url in seen_urls:
                continue

            # Lens often nests metadata in nearby containers; include parent text.
            title = link.get_text(" ", strip=True)
            parent_text = link.parent.get_text(" ", strip=True) if link.parent else ""
            text = " ".join(part for part in [title, parent_text] if part).strip()
            if not text:
                continue

            price, currency = self._extract_price(text)
            if price is None:
                continue

            if price > 25000:
                continue

            result.append(
                ComparableRecord(
                    source="google_lens",
                    title=title or "Image result",
                    price=price,
                    currency=currency,
                    condition=None,
                    url=target_url,
                    image_url=None,
                    listing_type="visual_match",
                    similarity=self._similarity(query, title or text),
                )
            )
            seen_urls.add(target_url)
            if len(result) >= max_items:
                break

        return result

    @retry_with_backoff
    async def search(
        self,
        query: str,
        use_image: bool = False,
        image_url: str | None = None,
        tracer: LensTracer | None = None,
    ) -> list[ComparableRecord]:
        if not use_image or not image_url:
            return []

        tracer = tracer or LensTracer(query)

        headers = {
            "User-Agent": "Mozilla/5.0",
            "Accept-Language": "en-CA,en;q=0.9",
            "Referer": "https://www.google.com/",
        }
        params = {
            "url": image_url,
            "hl": "en",
        }

        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True, headers=headers) as client:
            if settings.serpapi_api_key:
                try:
                    response = await client.get(self.structured_endpoint, params={
                        "engine": "google_lens", "url": image_url, "type": "visual_matches",
                        "country": "ca", "hl": "en", "api_key": settings.serpapi_api_key,
                    })
                except httpx.HTTPError:
                    raise RuntimeError("Google Lens provider could not be reached.") from None
                if response.is_error:
                    raise RuntimeError(f"Google Lens provider returned HTTP {response.status_code}.")
                try:
                    data = response.json()
                except ValueError:
                    raise RuntimeError("Google Lens provider returned an invalid response.") from None
                if not isinstance(data, dict) or data.get("error"):
                    raise RuntimeError("Google Lens provider could not complete the search.")

                raw_matches = data.get("visual_matches", [])
                tracer.trace("provider_response", source="serpapi", count=len(raw_matches))

                results = await self._priced_visual_matches(client, data, query=query)
                tracer.trace("extraction_stage", method="structured_api", count=len(results))
                return results
            response = await client.get(self.endpoint, params=params)
            response.raise_for_status()
            parsed = self.parse_html(response.text, query=query, max_items=8)
            tracer.trace("extraction_stage", method="html_fallback_initial", count=len(parsed))

            if len(parsed) >= 3:
                tracer.trace("final_selection", method="html_initial_sufficient", count=len(parsed))
                return parsed

            by_url: dict[str, ComparableRecord] = {item.url: item for item in parsed}
            candidates = self._extract_candidates(response.text, max_items=12)
            tracer.trace("extraction_stage", method="html_fallback_candidates", count=len(candidates))

            fetched_count = 0
            for title, target_url, context_text in candidates:
                if target_url in by_url:
                    continue
                try:
                    page_response = await client.get(target_url, timeout=10.0, follow_redirects=True)
                    page_response.raise_for_status()
                except Exception:  # noqa: BLE001
                    continue

                price, currency = self._extract_price_from_page(page_response.text)
                if price is None or price > 25000:
                    tracer.trace("extraction_stage", method="page_fetch_no_price", url=target_url, price=price)
                    continue

                by_url[target_url] = ComparableRecord(
                    source="google_lens",
                    title=title,
                    price=price,
                    currency=currency,
                    condition=None,
                    url=target_url,
                    image_url=None,
                    listing_type="visual_match",
                    similarity=self._similarity(query, title or context_text),
                )
                fetched_count += 1
                if len(by_url) >= 8:
                    break

            tracer.trace("extraction_stage", method="html_page_fetches", successful=fetched_count)

            if not by_url:
                raise SourceConfigurationError(
                    "Google Lens returned no priced matches. Configure SERPAPI_API_KEY using the setup guide "
                    "to enable structured visual results."
                )
            final_results = list(by_url.values())[:8]
            tracer.trace("final_selection", method="html_fallback", count=len(final_results))
            return final_results
