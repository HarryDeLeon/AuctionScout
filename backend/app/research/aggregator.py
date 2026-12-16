from __future__ import annotations

from dataclasses import dataclass
import math
from statistics import median

from app.research.sources.base import ComparableRecord


@dataclass
class AggregateResult:
    low: float | None
    high: float | None
    median: float | None
    sample_size: int
    confidence: float


def aggregate(comparables: list[ComparableRecord], min_similarity: float = 0.25) -> AggregateResult:
    filtered = [
        c
        for c in comparables
        if c.similarity >= min_similarity and ((c.normalized_price_cad is not None and c.normalized_price_cad > 0) or c.price > 0)
    ]
    if not filtered:
        return AggregateResult(low=None, high=None, median=None, sample_size=0, confidence=0.0)
    prices = sorted(c.normalized_price_cad if c.normalized_price_cad is not None else c.price for c in filtered)
    low = prices[0]
    high = prices[-1]
    med = float(median(prices))
    avg_similarity = sum(c.similarity for c in filtered) / len(filtered)
    sample_factor = min(1.0, len(filtered) / 12.0)
    if med > 0:
        variation = (high - low) / med
    else:
        variation = 1.0
    dispersion_factor = max(0.2, min(1.0, math.exp(-variation)))
    confidence = sample_factor * avg_similarity * dispersion_factor
    return AggregateResult(low=low, high=high, median=med, sample_size=len(filtered), confidence=round(confidence, 3))
