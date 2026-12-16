from __future__ import annotations

import re
from dataclasses import dataclass

from app.research.sources.base import ComparableRecord

SOURCE_TRUST = {
    "ebay_browse": 0.85,
    "ebay_web_fallback": 0.7,
    "duckduckgo_price": 0.6,
    "google_lens": 0.55,
}

BRANDS = {
    "milwaukee",
    "dewalt",
    "makita",
    "bosch",
    "ryobi",
    "ridgid",
    "craftsman",
    "snap-on",
    "snapon",
}


@dataclass
class ScoringContext:
    title: str
    description: str | None
    query: str
    clues: list[str] | None = None
    expected_brand: str | None = None
    expected_part_number: str | None = None
    expected_upc: str | None = None
    expected_shank_type: str | None = None


def _tokens(value: str) -> set[str]:
    return {t for t in re.findall(r"[a-zA-Z0-9]+", value.lower()) if len(t) > 2}


def _extract_model_codes(value: str) -> set[str]:
    return {
        t.lower()
        for t in re.findall(r"\b(?:[a-zA-Z]{1,4}[a-zA-Z0-9]*|[a-zA-Z0-9]{2,})(?:-[a-zA-Z0-9]{1,})*\b", value)
        if any(ch.isdigit() for ch in t)
    }


def _brand_score(base_text: str, comparable_title: str) -> float:
    base_tokens = _tokens(base_text)
    comp_tokens = _tokens(comparable_title)
    base_brands = base_tokens & BRANDS
    if not base_brands:
        # Unknown brand should be mildly penalized rather than treated as a strong neutral.
        return 0.35
    return 1.0 if bool(base_brands & comp_tokens) else 0.0


def _token_overlap_score(query: str, title: str) -> float:
    query_tokens = _tokens(query)
    title_tokens = _tokens(title)
    if not query_tokens:
        return 0.3
    overlap = len(query_tokens & title_tokens) / len(query_tokens)
    return max(0.0, min(1.0, overlap))


def _model_score(base_text: str, title: str) -> float:
    base_models = _extract_model_codes(base_text)
    if not base_models:
        # No model identifiers in the source lot should not add positive weight.
        return 0.0
    title_models = _extract_model_codes(title)
    if not title_models:
        return 0.0
    overlap = len(base_models & title_models)
    if overlap:
        return 1.0
    return 0.0


def _contains_token(text: str, token: str | None) -> bool:
    if not token:
        return False
    return token.lower() in text.lower()


def _upc_score(expected_upc: str | None, title: str) -> float:
    if not expected_upc:
        return 0.0
    upc_values = set(re.findall(r"\b\d{12}\b", title))
    if not upc_values:
        return 0.0
    return 1.0 if expected_upc in upc_values else 0.0


def _shank_score(expected_shank: str | None, title: str) -> tuple[float, bool]:
    if not expected_shank:
        return 0.0, False
    lowered = title.lower()
    has_max = "sds-max" in lowered or "sds max" in lowered
    has_plus = "sds-plus" in lowered or "sds plus" in lowered
    expected_lower = expected_shank.lower()
    expected_is_max = "max" in expected_lower
    expected_is_plus = "plus" in expected_lower

    if expected_is_max and has_plus:
        return 0.0, True
    if expected_is_plus and has_max:
        return 0.0, True
    if (expected_is_max and has_max) or (expected_is_plus and has_plus):
        return 1.0, False
    return 0.0, False


def score_comparable(context: ScoringContext, comparable: ComparableRecord) -> float:
    clue_text = " ".join(context.clues or [])
    base_text = f"{context.title} {context.description or ''} {clue_text}".strip()
    token_score = _token_overlap_score(context.query, comparable.title)
    expected_brand = context.expected_brand
    if expected_brand:
        brand_score = 1.0 if _contains_token(comparable.title, expected_brand) else 0.0
    else:
        brand_score = _brand_score(base_text, comparable.title)

    expected_part = context.expected_part_number
    if expected_part:
        model_score = 1.0 if _contains_token(comparable.title, expected_part) else 0.0
    else:
        model_score = _model_score(base_text, comparable.title)

    upc_score = _upc_score(context.expected_upc, comparable.title)
    shank_score, shank_conflict = _shank_score(context.expected_shank_type, comparable.title)
    source_trust = SOURCE_TRUST.get(comparable.source, 0.5)

    score = (
        0.28 * token_score
        + 0.22 * model_score
        + 0.18 * brand_score
        + 0.12 * upc_score
        + 0.08 * shank_score
        + 0.12 * source_trust
    )
    if shank_conflict:
        score -= 0.25

    return round(max(0.0, min(1.0, score)), 3)
