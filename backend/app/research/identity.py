from __future__ import annotations

import re
from enum import Enum

from pydantic import BaseModel, Field


class ItemCondition(str, Enum):
    NEW = "new"
    OPEN_BOX = "open_box"
    USED_EXCELLENT = "used_excellent"
    USED_GOOD = "used_good"
    USED_FAIR = "used_fair"
    REFURBISHED = "refurbished"
    FOR_PARTS = "for_parts"
    UNKNOWN = "unknown"


class ProductIdentity(BaseModel):
    brand: str | None = None
    manufacturer_part_number: str | None = None
    upc: str | None = None
    product_name: str | None = None
    product_category: str | None = None
    diameter_inches: float | None = None
    overall_length_inches: float | None = None
    shank_type: str | None = None
    condition: ItemCondition = ItemCondition.UNKNOWN
    identifiers_verified: bool = False
    alternative_part_numbers: list[str] = Field(default_factory=list)
    extraction_notes: list[str] = Field(default_factory=list)
    evidence: dict[str, list[str]] = Field(default_factory=dict)

    def to_query_terms(self) -> list[str]:
        terms: list[str] = []
        if self.brand:
            terms.append(self.brand)
        if self.manufacturer_part_number:
            terms.append(self.manufacturer_part_number)
        if self.upc:
            terms.append(self.upc)
        if self.shank_type:
            terms.append(self.shank_type)
        if self.diameter_inches is not None:
            terms.append(f"{self.diameter_inches:g} inch")
        if self.overall_length_inches is not None:
            terms.append(f"{self.overall_length_inches:g} inch")
        return terms


KNOWN_BRANDS = {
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


def _unique_preserve(values: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for value in values:
        key = value.lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(value)
    return out


def _fraction_to_float(value: str) -> float | None:
    text = value.strip()
    if not text:
        return None

    text = text.replace("\u2011", "-").replace("\u2013", "-").replace("\u2014", "-")
    text = re.sub(r"\s+", " ", text)

    # 11-3/8
    if re.fullmatch(r"\d+-\d+/\d+", text):
        whole, fraction = text.split("-", 1)
        num, den = fraction.split("/", 1)
        den_i = int(den)
        if den_i == 0:
            return None
        return int(whole) + (int(num) / den_i)

    # 11 3/8
    if re.fullmatch(r"\d+\s+\d+/\d+", text):
        whole, fraction = text.split(" ", 1)
        num, den = fraction.split("/", 1)
        den_i = int(den)
        if den_i == 0:
            return None
        return int(whole) + (int(num) / den_i)

    # 3/8
    if re.fullmatch(r"\d+/\d+", text):
        num, den = text.split("/", 1)
        den_i = int(den)
        if den_i == 0:
            return None
        return int(num) / den_i

    # 11.375 or 11
    try:
        return float(text)
    except ValueError:
        return None


def _extract_brand(text: str) -> str | None:
    text_lower = text.lower()
    for brand in KNOWN_BRANDS:
        if brand in text_lower:
            if brand == "snapon":
                return "Snap-on"
            return brand.title()
    return None


def _normalize_part(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9-]", "", value).upper()


def _extract_part_numbers(text: str) -> list[str]:
    # Prefer model-style tokens containing digits and optional hyphens.
    candidates = re.findall(
        r"\b(?:[A-Za-z]{1,4}[A-Za-z0-9]*|[A-Za-z0-9]{2,})(?:-[A-Za-z0-9]{1,})*\b",
        text,
    )
    values: list[str] = []
    for token in candidates:
        if not any(ch.isdigit() for ch in token):
            continue
        if "/" in token:
            continue
        if re.fullmatch(r"\d+[xX]\d+(?:[-.][A-Za-z0-9]+)*", token):
            continue
        normalized = _normalize_part(token)
        if len(normalized) < 4:
            continue
        if normalized.isdigit() and len(normalized) == 12:
            # Preserve 12-digit identifiers for UPC extraction, not part numbers.
            continue
        values.append(normalized)
    return _unique_preserve(values)


def _upc_check_digit_ok(upc: str) -> bool:
    if not re.fullmatch(r"\d{12}", upc):
        return False
    digits = [int(d) for d in upc]
    expected = digits[-1]
    odds = sum(digits[idx] for idx in range(0, 11, 2))
    evens = sum(digits[idx] for idx in range(1, 11, 2))
    calc = (10 - ((odds * 3 + evens) % 10)) % 10
    return calc == expected


def _extract_upc(text: str) -> tuple[str | None, bool]:
    for match in re.finditer(r"\b\d{12}\b", text):
        candidate = match.group(0)
        if _upc_check_digit_ok(candidate):
            return candidate, True
    return None, False


def _extract_dimensions(text: str) -> tuple[float | None, float | None]:
    # Common compact notation: 4x11-3/8
    combo = re.search(r"\b(\d+(?:\.\d+)?)\s*[xX]\s*(\d+(?:[\s-]\d+/\d+|\.\d+)?)\b", text)
    if combo:
        diameter = _fraction_to_float(combo.group(1))
        length = _fraction_to_float(combo.group(2))
        return diameter, length

    diameter: float | None = None
    length: float | None = None

    diameter_match = re.search(
        r"\b(?:diameter|dia\.?|ø)\s*[:=]?\s*(\d+(?:\.\d+)?(?:\s+\d+/\d+|\-\d+/\d+)?)\s*(?:inches|inch|in|\")\b",
        text,
        flags=re.IGNORECASE,
    )
    if diameter_match:
        diameter = _fraction_to_float(diameter_match.group(1))

    length_match = re.search(
        r"\b(?:length|overall\s+length|oal)\s*[:=]?\s*(\d+(?:\.\d+)?(?:\s+\d+/\d+|\-\d+/\d+)?)\s*(?:inches|inch|in|\")\b",
        text,
        flags=re.IGNORECASE,
    )
    if length_match:
        length = _fraction_to_float(length_match.group(1))

    return diameter, length


def _extract_shank(text: str) -> str | None:
    lowered = text.lower()
    if "sds-max" in lowered or "sds max" in lowered:
        return "SDS-Max"
    if "sds-plus" in lowered or "sds plus" in lowered:
        return "SDS-Plus"
    return None


def _extract_condition(text: str) -> ItemCondition:
    lowered = text.lower()
    if "for parts" in lowered or "not working" in lowered:
        return ItemCondition.FOR_PARTS
    if "refurb" in lowered:
        return ItemCondition.REFURBISHED
    if "open box" in lowered:
        return ItemCondition.OPEN_BOX
    if "new" in lowered and "like new" not in lowered:
        return ItemCondition.NEW
    if "used" in lowered or "pre-owned" in lowered:
        if "excellent" in lowered:
            return ItemCondition.USED_EXCELLENT
        if "fair" in lowered:
            return ItemCondition.USED_FAIR
        return ItemCondition.USED_GOOD
    return ItemCondition.UNKNOWN


class ProductIdentityExtractor:
    def extract(self, title: str, description: str | None, clues: list[str] | None = None) -> ProductIdentity:
        full_text = " ".join(part for part in [title, description or "", " ".join(clues or [])] if part).strip()
        evidence: dict[str, list[str]] = {}
        notes: list[str] = []

        brand = _extract_brand(full_text)
        if brand:
            evidence["brand"] = ["title/description"]

        part_numbers = _extract_part_numbers(full_text)
        primary_part = part_numbers[0] if part_numbers else None
        alternatives = part_numbers[1:] if len(part_numbers) > 1 else []
        if primary_part:
            evidence["manufacturer_part_number"] = ["title/description"]
        if alternatives:
            notes.append("Multiple possible part numbers found; review recommended.")

        upc, upc_verified = _extract_upc(full_text)
        if upc:
            evidence["upc"] = ["title/description"]

        diameter_inches, overall_length_inches = _extract_dimensions(full_text)
        if diameter_inches is not None:
            evidence["diameter_inches"] = ["title/description"]
        if overall_length_inches is not None:
            evidence["overall_length_inches"] = ["title/description"]

        shank_type = _extract_shank(full_text)
        if shank_type:
            evidence["shank_type"] = ["title/description"]

        condition = _extract_condition(full_text)
        if condition is not ItemCondition.UNKNOWN:
            evidence["condition"] = ["title/description"]

        identifiers_verified = bool(upc_verified)

        if primary_part and not re.search(r"\b(model|part|mpn)\b", full_text, flags=re.IGNORECASE):
            notes.append("Part number inferred from text token; not explicitly labeled as model/part.")

        identity = ProductIdentity(
            brand=brand,
            manufacturer_part_number=primary_part,
            upc=upc,
            product_name=title.strip() or None,
            product_category="concrete_core_bit" if "core bit" in full_text.lower() else None,
            diameter_inches=diameter_inches,
            overall_length_inches=overall_length_inches,
            shank_type=shank_type,
            condition=condition,
            identifiers_verified=identifiers_verified,
            alternative_part_numbers=alternatives,
            extraction_notes=notes,
            evidence=evidence,
        )
        return identity
