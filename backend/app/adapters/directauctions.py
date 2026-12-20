from __future__ import annotations

import re

import httpx
from bs4 import BeautifulSoup

from app.adapters.base import LotRecord
from app.adapters.helpers import parse_price, resolve_link


class DirectAuctionsAdapter:
    name = "directauctions"
    url_patterns = [re.compile(r"directauctions\.com", re.IGNORECASE)]

    def parse_lots(self, html: str, source_url: str, max_items: int = 50) -> list[LotRecord]:
        soup = BeautifulSoup(html, "html.parser")
        lots: list[LotRecord] = []

        # DirectAuctions uses gridItem containers for each lot
        cards = soup.select("div.gridItem")

        for card in cards:
            if len(lots) >= max_items:
                break

            # Extract title from the link's title attribute or span.gridView_title
            link_el = card.select_one("a.row_thumbnail")
            if not link_el:
                continue

            title = link_el.get("title", "").strip()
            if not title:
                # Fallback to span.gridView_title
                title_span = card.select_one("span.gridView_title")
                if title_span:
                    title = title_span.get_text(" ", strip=True)
                    # Remove lot number prefix (e.g., "1001 - ")
                    if " - " in title:
                        title = title.split(" - ", 1)[1]

            if not title or len(title) < 4:
                continue

            # Extract lot number from i.gridView_lotnum
            lot_number = None
            lot_num_el = card.select_one("i.gridView_lotnum")
            if lot_num_el:
                lot_number = lot_num_el.get_text(" ", strip=True).rstrip("-").strip()

            # Extract image URL
            image_url = None
            img_el = card.select_one("img.gridView_thumbnail")
            if img_el:
                image_url = img_el.get("src")

            # Extract lot URL
            lot_url = link_el.get("href")

            # Extract description
            description = None
            desc_el = card.select_one("div.gridView_description")
            if desc_el:
                description = desc_el.get_text(" ", strip=True)

            # Extract starting price from div.startpriceestimates
            current_bid = None
            price_el = card.select_one("div.startpriceestimates")
            if price_el:
                price_text = price_el.get_text(" ", strip=True)
                current_bid = parse_price(price_text)

            lots.append(
                LotRecord(
                    lot_number=lot_number,
                    title=title,
                    description=description,
                    image_url=image_url,
                    current_bid=current_bid,
                    opening_bid=None,
                    estimate_low=None,
                    estimate_high=None,
                    currency="USD",
                    buyers_premium_pct=None,
                    ends_at=None,
                    lot_url=lot_url,
                    raw={"source": "directauctions"},
                    confidence=0.75,
                )
            )

        return lots

    async def fetch_lots(self, url: str, max_items: int = 50) -> list[LotRecord]:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 AuctionScout/1.0"
        }
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True, headers=headers) as client:
            response = await client.get(url)
            response.raise_for_status()
        return self.parse_lots(response.text, source_url=url, max_items=max_items)
