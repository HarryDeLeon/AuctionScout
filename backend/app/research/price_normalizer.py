from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Protocol

from app.research.sources.base import ComparableRecord


PRICE_TYPE_NEW_RETAIL = "new_retail_asking"
PRICE_TYPE_USED_ASKING = "used_asking"
PRICE_TYPE_COMPLETED_SALE = "completed_sale"
PRICE_TYPE_MSRP = "msrp"
PRICE_TYPE_AUCTION_HAMMER = "auction_hammer"
PRICE_TYPE_UNKNOWN = "unknown"


class FxRateProvider(Protocol):
    def get_cad_rate(self, currency: str) -> tuple[float, str, datetime]:
        ...


@dataclass
class StaticFxRateProvider:
    usd_to_cad: float = 1.36
    source: str = "static-config"

    def get_cad_rate(self, currency: str) -> tuple[float, str, datetime]:
        normalized = (currency or "CAD").upper()
        now = datetime.now(timezone.utc)
        if normalized == "CAD":
            return 1.0, self.source, now
        if normalized == "USD":
            return self.usd_to_cad, self.source, now
        # Unknown currencies are left unchanged but marked with default 1.0.
        return 1.0, f"{self.source}:unmapped:{normalized}", now


def _condition_from_title(record: ComparableRecord) -> str:
    title = (record.title or "").lower()
    condition = (record.condition or "").lower()
    combined = f"{title} {condition}"

    if any(token in combined for token in ["for parts", "damaged", "not working"]):
        return "for_parts"
    if "refurb" in combined:
        return "refurbished"
    if any(token in combined for token in ["new", "sealed", "brand new", "open box"]):
        return "new"
    if any(token in combined for token in ["used", "pre-owned", "preowned"]):
        return "used"
    return "unknown"


def classify_price_type(record: ComparableRecord) -> str:
    listing_type = (record.listing_type or "").lower()
    title = (record.title or "").lower()

    if "completed" in listing_type or "sold" in listing_type:
        return PRICE_TYPE_COMPLETED_SALE
    if "auction_hammer" in listing_type or "hammer" in listing_type:
        return PRICE_TYPE_AUCTION_HAMMER
    if "msrp" in listing_type or "msrp" in title:
        return PRICE_TYPE_MSRP

    condition = _condition_from_title(record)
    if listing_type in {"retail", "active_ask", "visual_match"}:
        if condition == "new":
            return PRICE_TYPE_NEW_RETAIL
        if condition in {"used", "refurbished", "for_parts"}:
            return PRICE_TYPE_USED_ASKING
        if listing_type == "retail":
            # Retail listings default to new-asking unless stated otherwise.
            return PRICE_TYPE_NEW_RETAIL
        return PRICE_TYPE_USED_ASKING

    return PRICE_TYPE_UNKNOWN


def normalize_comparable_price(record: ComparableRecord, fx_provider: FxRateProvider) -> ComparableRecord:
    currency = (record.currency or "CAD").upper()
    rate, source, at = fx_provider.get_cad_rate(currency)

    record.original_price = record.price
    record.original_currency = currency
    record.fx_rate = round(rate, 6)
    record.fx_rate_source = source
    record.fx_rate_timestamp = at.isoformat()
    record.normalized_price_cad = round(record.price * rate, 2)
    record.price_type = classify_price_type(record)
    return record
