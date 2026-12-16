from __future__ import annotations

import re
from dataclasses import dataclass

from app.research.identity import ProductIdentity
from app.research.sources.base import ComparableRecord


ACCEPTED_DECISIONS = {"exact_match", "strong_comparable", "possible_comparable"}


@dataclass
class MatchOutcome:
    decision: str
    score: float
    reasons: list[str]
    conflict_reasons: list[str]


def _extract_upcs(text: str) -> set[str]:
    return set(re.findall(r"\b\d{12}\b", text))


def _extract_model_codes(text: str) -> set[str]:
    return {
        token.upper()
        for token in re.findall(r"\b(?:[A-Za-z]{1,4}[A-Za-z0-9]*|[A-Za-z0-9]{2,})(?:-[A-Za-z0-9]{1,})*\b", text)
        if any(ch.isdigit() for ch in token) and "/" not in token
    }


def _extract_dims(text: str) -> tuple[float | None, float | None]:
    combo = re.search(r"\b(\d+(?:\.\d+)?)\s*[xX]\s*(\d+(?:\.\d+)?)\b", text)
    if combo:
        return float(combo.group(1)), float(combo.group(2))

    diameter_match = re.search(
        r"\b(?:diameter|dia\.?|ø)\s*[:=]?\s*(\d+(?:\.\d+)?)\s*(?:inches|inch|in|\")\b",
        text,
        flags=re.IGNORECASE,
    )
    length_match = re.search(
        r"\b(?:length|overall\s+length|oal)\s*[:=]?\s*(\d+(?:\.\d+)?)\s*(?:inches|inch|in|\")\b",
        text,
        flags=re.IGNORECASE,
    )
    diameter = float(diameter_match.group(1)) if diameter_match else None
    length = float(length_match.group(1)) if length_match else None
    return diameter, length


def _shank_from_text(text: str) -> str | None:
    lowered = text.lower()
    if "sds-max" in lowered or "sds max" in lowered:
        return "SDS-Max"
    if "sds-plus" in lowered or "sds plus" in lowered:
        return "SDS-Plus"
    return None


def evaluate_match(identity: ProductIdentity, comparable: ComparableRecord, score_0_to_1: float, query: str) -> MatchOutcome:
    title = comparable.title or ""
    lowered_title = title.lower()
    lowered_query = (query or "").lower()

    reasons: list[str] = []
    conflicts: list[str] = []

    weights = {
        "part": 40,
        "upc": 25,
        "brand": 10,
        "product_type": 10,
        "dimensions": 10,
        "compatibility": 5,
    }

    weighted_score = 0.0
    part_matched = False
    upc_matched = False

    if identity.manufacturer_part_number:
        title_models = _extract_model_codes(title)
        expected_part = identity.manufacturer_part_number.upper()
        if expected_part in title_models:
            weighted_score += weights["part"]
            part_matched = True
            reasons.append("Manufacturer part number matches.")
        elif title_models:
            conflicts.append("Conflicting manufacturer part number detected.")

    if identity.upc:
        title_upcs = _extract_upcs(title)
        if identity.upc in title_upcs:
            weighted_score += weights["upc"]
            upc_matched = True
            reasons.append("UPC matches.")
        elif title_upcs:
            conflicts.append("Conflicting UPC detected.")

    if identity.brand:
        if identity.brand.lower() in lowered_title:
            weighted_score += weights["brand"]
            reasons.append("Brand matches.")

    if identity.product_category:
        if identity.product_category == "concrete_core_bit":
            if "core bit" in lowered_title:
                weighted_score += weights["product_type"]
                reasons.append("Product type aligns with core bit category.")
            elif any(token in lowered_title for token in ["diamond", "wet core", "hole saw"]):
                conflicts.append("Different cutting technology or product class indicated.")

    if identity.shank_type:
        observed_shank = _shank_from_text(title)
        if observed_shank == identity.shank_type:
            weighted_score += weights["compatibility"]
            reasons.append("Shank type matches.")
        elif observed_shank and observed_shank != identity.shank_type:
            conflicts.append(f"Shank incompatibility ({observed_shank} vs {identity.shank_type}).")

    observed_diameter, _observed_length = _extract_dims(title)
    if identity.diameter_inches is not None and observed_diameter is not None:
        if abs(identity.diameter_inches - observed_diameter) <= 0.125:
            weighted_score += weights["dimensions"]
            reasons.append("Diameter aligns within tolerance.")
        else:
            conflicts.append("Diameter mismatch.")

    if not reasons:
        reasons.append("Limited structured evidence; treated as low-confidence comparable.")

    score = round(max(weighted_score, score_0_to_1 * 100.0), 1)

    if conflicts:
        if any("UPC" in conflict or "part number" in conflict for conflict in conflicts):
            decision = "rejected"
        else:
            decision = "related_product"
    else:
        if score >= 90 and (part_matched or upc_matched):
            decision = "exact_match"
        elif score >= 75:
            decision = "strong_comparable"
        elif score >= 45:
            decision = "possible_comparable"
        else:
            query_tokens = {token for token in re.findall(r"[a-zA-Z0-9]+", lowered_query) if len(token) > 2}
            title_tokens = {token for token in re.findall(r"[a-zA-Z0-9]+", lowered_title) if len(token) > 2}
            overlap = (len(query_tokens & title_tokens) / len(query_tokens)) if query_tokens else 0.0
            if overlap >= 0.35:
                decision = "possible_comparable"
                reasons.append("Token overlap supports weak comparable status.")
            else:
                decision = "related_product"

    return MatchOutcome(decision=decision, score=score, reasons=reasons, conflict_reasons=conflicts)
