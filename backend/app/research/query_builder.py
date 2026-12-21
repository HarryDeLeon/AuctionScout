from __future__ import annotations

import re

from app.research.semantic_expansion import expand_query

NOISE_PATTERNS = [
    r"\blot\s*\d+\b",
    r"\bas is\b",
    r"\bsee pics?\b",
    r"\bno reserve\b",
    r"\bassorted\b",
]

BULK_MARKERS = ["box of", "lot of", "assorted", "mixed lot"]


def _normalize_text(title: str, description: str | None) -> tuple[str, bool]:
    text = f"{title} {description or ''}".strip()
    normalized = text.lower()
    is_bulk = any(marker in normalized for marker in BULK_MARKERS)

    clean = text
    for pattern in NOISE_PATTERNS:
        clean = re.sub(pattern, " ", clean, flags=re.IGNORECASE)
    clean = re.sub(r"\s+", " ", clean).strip()
    return clean, is_bulk


def _tokenize(text: str) -> list[str]:
    return [tok for tok in re.findall(r"[A-Za-z0-9\-/]+", text) if tok]


def build_queries(
    title: str,
    description: str | None,
    llm_enabled: bool = True,
    extra_terms: list[str] | None = None,
    identity_terms: list[str] | None = None,
) -> tuple[list[str], bool]:
    del llm_enabled
    clean, is_bulk = _normalize_text(title=title, description=description)
    tokens = _tokenize(clean)
    if not tokens:
        return [""], is_bulk

    primary = " ".join(tokens[:12])

    # Keep the first query broad, then add narrower variants for better recall.
    compact = " ".join(tokens[:8])
    alpha_num = [t for t in tokens if any(ch.isdigit() for ch in t)]
    if alpha_num:
        model_focused = " ".join((tokens[:4] + alpha_num)[:12])
    else:
        model_focused = " ".join(tokens[:10])

    variants = [primary, compact, model_focused]
    if identity_terms:
        clean_identity_terms = [term.strip() for term in identity_terms if term and term.strip()]
        if clean_identity_terms:
            if len(clean_identity_terms) >= 2:
                # Search the strongest identity tokens without auction-title noise.
                variants.append(" ".join(clean_identity_terms[:2]))
            identity_query = " ".join((tokens[:6] + clean_identity_terms[:6])[:12])
            variants.append(identity_query)
    if extra_terms:
        clue_terms = [term.strip() for term in extra_terms if term and term.strip()]
        if clue_terms:
            clue_query = " ".join((tokens[:8] + clue_terms[:4])[:12])
            variants.append(clue_query)

    # Apply semantic expansion to each variant
    expanded_variants: list[str] = []
    for variant in variants:
        semantic_variants = expand_query(variant)
        expanded_variants.extend(semantic_variants)

    # Deduplicate all variants (original + semantic)
    deduped: list[str] = []
    seen: set[str] = set()
    for variant in expanded_variants:
        normalized_variant = re.sub(r"\s+", " ", variant).strip().lower()
        if not normalized_variant or normalized_variant in seen:
            continue
        seen.add(normalized_variant)
        deduped.append(variant)
    return deduped or [primary], is_bulk


def build_query(
    title: str,
    description: str | None,
    llm_enabled: bool = True,
    extra_terms: list[str] | None = None,
    identity_terms: list[str] | None = None,
) -> tuple[str, bool]:
    queries, is_bulk = build_queries(
        title=title,
        description=description,
        llm_enabled=llm_enabled,
        extra_terms=extra_terms,
        identity_terms=identity_terms,
    )
    if llm_enabled:
        # Placeholder for future model enrichment; currently deterministic.
        return queries[0], is_bulk
    return queries[0], is_bulk
