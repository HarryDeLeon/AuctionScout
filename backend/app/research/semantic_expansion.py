from __future__ import annotations

import re

SHORTHAND_EXPANSIONS = {
    r"\bM12\b": "Milwaukee M12",
    r"\bM18\b": "Milwaukee M18",
    r"\bXR\b": "DeWalt XR",
    r"\bLi\b": "Lithium Ion",
    r"\bNiCD\b": "Nickel Cadmium",
    r"\bNiMH\b": "Nickel Metal Hydride",
    r"\bLiPo\b": "Lithium Polymer",
    r'1/2"': "1/2 inch",
    r'3/8"': "3/8 inch",
    r'1/4"': "1/4 inch",
}

SYNONYM_EXPANSIONS = {
    "battery": ["battery", "cell", "pack"],
    "tool": ["tool", "power tool", "cordless"],
    "drill": ["drill", "drill driver", "power drill"],
    "impact": ["impact", "impact driver", "impact wrench"],
    "kit": ["kit", "set", "bundle"],
    "case": ["case", "bag", "storage"],
    "charger": ["charger", "charging", "power station"],
    "saw": ["saw", "circular saw", "power saw"],
    "grinder": ["grinder", "angle grinder"],
    "vacuum": ["vacuum", "shop vac", "dust collector"],
}

BRAND_VARIATIONS = {
    "milwaukee": ["Milwaukee", "MILWAUKEE", "MWK"],
    "dewalt": ["DeWalt", "DEWALT", "DW"],
    "makita": ["Makita", "MAKITA"],
    "bosch": ["Bosch", "BOSCH"],
    "ryobi": ["Ryobi", "RYOBI"],
    "ridgid": ["Ridgid", "RIDGID"],
    "hilti": ["Hilti", "HILTI"],
    "festool": ["Festool", "FESTOOL"],
    "metabo": ["Metabo", "METABO"],
}


def expand_query(query: str) -> list[str]:
    """
    Expand a query with semantic variants to improve search coverage.
    Returns the original query plus semantic expansions, deduplicated.
    """
    if not query or not query.strip():
        return [query]

    variants = [query]
    seen = {_normalize_for_dedup(query)}

    # Apply shorthand expansions (case-insensitive)
    for pattern, expansion in SHORTHAND_EXPANSIONS.items():
        if re.search(pattern, query, flags=re.IGNORECASE):
            expanded = re.sub(pattern, expansion, query, flags=re.IGNORECASE)
            norm_expanded = _normalize_for_dedup(expanded)
            if norm_expanded not in seen:
                variants.append(expanded)
                seen.add(norm_expanded)

    # Apply synonym expansions
    tokens = query.split()
    for i, token in enumerate(tokens):
        token_lower = token.lower().strip(".,;:!?-/")
        if token_lower in SYNONYM_EXPANSIONS:
            # For each synonym variant, create a new query
            for synonym in SYNONYM_EXPANSIONS[token_lower]:
                new_tokens = tokens.copy()
                new_tokens[i] = synonym
                new_query = " ".join(new_tokens)
                norm_new = _normalize_for_dedup(new_query)
                if norm_new not in seen:
                    variants.append(new_query)
                    seen.add(norm_new)

    # Apply brand case variations (keep original but add common variants)
    for query_lower, variations in BRAND_VARIATIONS.items():
        if query_lower in query.lower():
            for brand_variant in variations:
                # Case-insensitive replacement
                pattern = re.compile(re.escape(query_lower), re.IGNORECASE)
                expanded = pattern.sub(brand_variant, query, count=1)
                norm_expanded = _normalize_for_dedup(expanded)
                if norm_expanded not in seen:
                    variants.append(expanded)
                    seen.add(norm_expanded)

    return variants if variants else [query]


def _normalize_for_dedup(query: str) -> str:
    """Normalize a query for deduplication comparison."""
    return " ".join(query.lower().split())


def semantic_rank(query: str, expanded_queries: list[str]) -> int:
    """Return the index of a query in the expanded list (lower = more specific/preferred)."""
    for i, q in enumerate(expanded_queries):
        if _normalize_for_dedup(q) == _normalize_for_dedup(query):
            return i
    return len(expanded_queries)
