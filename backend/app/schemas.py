from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, HttpUrl


class SearchCreate(BaseModel):
    name: str | None = Field(default=None, max_length=160)
    url: HttpUrl
    min_price: float | None = Field(default=None, ge=0)
    max_price: float | None = Field(default=None, ge=0)
    max_items: int = Field(default=20, ge=1, le=200)
    price_sort_order: Literal["asc", "desc"] = "asc"
    keywords: str | None = None
    include_sold_items: bool = Field(default=False)


class SearchSummary(BaseModel):
    id: int
    name: str | None
    url: str
    site: str
    status: str
    progress_done: int
    progress_total: int
    price_sort_order: Literal["asc", "desc"]
    include_sold_items: bool
    warning: str | None
    error: str | None
    created_at: str
    finished_at: str | None


class ComparableOut(BaseModel):
    id: int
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
    match_reasons: list[str] = Field(default_factory=list)
    conflict_reasons: list[str] = Field(default_factory=list)
    user_decision: Literal["pending", "accepted", "rejected"] = "pending"
    user_decision_note: str | None = None
    user_decision_at: str | None = None


class ComparableDecisionRequest(BaseModel):
    decision: Literal["pending", "accepted", "rejected"]
    note: str | None = Field(default=None, max_length=500)


class ValuationBandOut(BaseModel):
    low: float
    high: float
    median: float
    sample_size: int


class ValuationOut(BaseModel):
    new_retail: ValuationBandOut | None = None
    used_market: ValuationBandOut | None = None
    completed_sales: ValuationBandOut | None = None
    expected_resale_value: float | None = None
    max_total_acquisition_cost: float | None = None
    max_recommended_hammer_bid: float | None = None
    confidence_label: str
    evidence_count: int
    insufficient_evidence: bool
    assumptions: dict[str, float] = Field(default_factory=dict)
    current_bid_all_in_cost: float | None = None
    current_bid_margin_indicator: str


class ResearchRunOut(BaseModel):
    id: int
    query_text: str
    query_source: str
    status: str
    low: float | None
    high: float | None
    median: float | None
    sample_size: int
    confidence: float
    warning: str | None
    valuation: ValuationOut | None = None
    comparables: list[ComparableOut] = Field(default_factory=list)


class LotOut(BaseModel):
    id: int
    lot_number: str | None
    title: str
    description: str | None
    image_url: str | None
    current_bid: float | None
    opening_bid: float | None
    estimate_low: float | None
    estimate_high: float | None
    currency: str
    buyers_premium_pct: float | None
    ends_at: str | None
    lot_url: str | None
    confidence: float
    latest_research: ResearchRunOut | None = None


class SearchDetail(SearchSummary):
    min_price: float | None
    max_price: float | None
    max_items: int
    keywords: str | None
    lots: list[LotOut]


class LotDetail(LotOut):
    research_runs: list[ResearchRunOut]


class SearchCreateResponse(BaseModel):
    search_id: int


class RerunResearchRequest(BaseModel):
    query: str | None = None
    use_image: bool = False


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str


class UserResponse(BaseModel):
    id: int
    username: str
