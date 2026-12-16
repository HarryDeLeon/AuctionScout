from __future__ import annotations

import re
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup, Tag

from app.adapters.base import LotRecord
from app.adapters.helpers import parse_price, resolve_link


class ICollectorAdapter:
    name = "icollector"
    url_patterns = [re.compile(r"icollector\.com", re.IGNORECASE)]

    _item_link_pattern = re.compile(r"_i\d+", re.IGNORECASE)
    _pagination_pattern = re.compile(r"_p(\d+)\b", re.IGNORECASE)

    @staticmethod
    def _is_useful_title(text: str) -> bool:
        if len(text) < 8:
            return False
        lowered = text.lower()
        blocked = {
            "details...",
            "place bid",
            "bookmark",
            "create account",
            "sign in",
            "search lots",
            "browse auctions",
        }
        return lowered not in blocked

    @classmethod
    def _extract_page_number(cls, url: str) -> int:
        match = cls._pagination_pattern.search(url)
        if not match:
            return 1
        try:
            return int(match.group(1))
        except ValueError:
            return 1

    @staticmethod
    def _extract_lot_number(text: str) -> str | None:
        # iCollector often renders lot labels like "2994 - Title".
        match = re.search(r"\b(\d{2,6})\s*-\s*", text)
        if match:
            return match.group(1)
        return None

    @staticmethod
    def _extract_bid_values(text: str) -> tuple[float | None, float | None]:
        current_match = re.search(r"Current\s+Bid\s*:\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)", text, flags=re.IGNORECASE)
        start_match = re.search(r"Start\s+Price\s*:?\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)", text, flags=re.IGNORECASE)
        current_bid = parse_price(current_match.group(1)) if current_match else None
        opening_bid = parse_price(start_match.group(1)) if start_match else None
        return current_bid, opening_bid

    @staticmethod
    def _card_from_anchor(anchor: Tag) -> Tag:
        for parent in anchor.parents:
            if not isinstance(parent, Tag):
                continue
            if parent.name in {"li", "tr", "article"}:
                return parent
            if parent.name == "div":
                text = parent.get_text(" ", strip=True)
                if "details..." in text.lower() and (
                    "current bid" in text.lower() or "start price" in text.lower() or "no bids yet" in text.lower()
                ):
                    return parent
        return anchor.parent if isinstance(anchor.parent, Tag) else anchor

    def parse_lots(self, html: str, source_url: str, max_items: int = 50) -> list[LotRecord]:
        soup = BeautifulSoup(html, "html.parser")
        lots: list[LotRecord] = []
        seen_urls: set[str] = set()

        for anchor in soup.select("a[href]"):
            if len(lots) >= max_items:
                break
            href = anchor.get("href")
            if not href or not self._item_link_pattern.search(href):
                continue

            title = anchor.get_text(" ", strip=True)
            if not self._is_useful_title(title):
                continue

            lot_url = resolve_link(source_url, href)
            if not lot_url or lot_url in seen_urls:
                continue
            seen_urls.add(lot_url)

            card = self._card_from_anchor(anchor)
            context_text = card.get_text(" ", strip=True)
            current_bid, opening_bid = self._extract_bid_values(context_text)
            lot_number = self._extract_lot_number(context_text)
            image_el = card.select_one("img[src]")

            lots.append(
                LotRecord(
                    lot_number=lot_number,
                    title=title,
                    description=None,
                    image_url=resolve_link(source_url, image_el.get("src") if image_el else None),
                    current_bid=current_bid,
                    opening_bid=opening_bid,
                    estimate_low=None,
                    estimate_high=None,
                    currency="CAD",
                    buyers_premium_pct=None,
                    ends_at=None,
                    lot_url=lot_url,
                    is_active=True,
                    raw={"source": "icollector_html"},
                    confidence=0.72,
                )
            )

        return lots

    def _pagination_urls(self, html: str, source_url: str) -> list[str]:
        soup = BeautifulSoup(html, "html.parser")
        parsed = urlparse(source_url)
        urls: set[str] = {source_url}

        for anchor in soup.select("a[href]"):
            href = anchor.get("href")
            if not href:
                continue
            if not self._pagination_pattern.search(href):
                continue
            resolved = resolve_link(source_url, href)
            if not resolved:
                continue
            resolved_parsed = urlparse(resolved)
            if resolved_parsed.netloc != parsed.netloc:
                continue
            urls.add(resolved)

        return sorted(urls, key=self._extract_page_number)

    async def fetch_lots(self, url: str, max_items: int = 50) -> list[LotRecord]:
        headers = {"User-Agent": "Mozilla/5.0 AuctionScout/1.0"}
        all_lots: list[LotRecord] = []

        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True, headers=headers) as client:
            first_response = await client.get(url)
            first_response.raise_for_status()

            page_urls = self._pagination_urls(first_response.text, url)

            for page_url in page_urls:
                if page_url == url:
                    html = first_response.text
                else:
                    response = await client.get(page_url)
                    response.raise_for_status()
                    html = response.text

                remaining = max_items - len(all_lots)
                if remaining <= 0:
                    break
                page_lots = self.parse_lots(html, source_url=page_url, max_items=remaining)
                all_lots.extend(page_lots)

        return all_lots[:max_items]
