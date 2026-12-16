from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field
from typing import Protocol


@dataclass
class ComparableRecord:
    source: str
    title: str
    price: float
    currency: str
    condition: str | None
    url: str
    image_url: str | None
    listing_type: str
    similarity: float
    price_type: str = "unknown"
    original_price: float | None = None
    original_currency: str | None = None
    normalized_price_cad: float | None = None
    fx_rate: float | None = None
    fx_rate_source: str | None = None
    fx_rate_timestamp: str | None = None
    match_score: float | None = None
    match_decision: str = "pending"
    match_reasons: list[str] = field(default_factory=list)
    conflict_reasons: list[str] = field(default_factory=list)


class SourceConfigurationError(RuntimeError):
    pass


class PriceSource(Protocol):
    async def search(
        self,
        query: str,
        use_image: bool = False,
        image_url: str | None = None,
    ) -> list[ComparableRecord]:
        ...
