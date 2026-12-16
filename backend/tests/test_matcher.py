from app.research.identity import ProductIdentity
from app.research.matcher import evaluate_match
from app.research.sources.base import ComparableRecord


def _comp(title: str, similarity: float = 0.7) -> ComparableRecord:
    return ComparableRecord(
        source="ebay_browse",
        title=title,
        price=120.0,
        currency="CAD",
        condition="new",
        url="https://example.com/item",
        image_url=None,
        listing_type="active_ask",
        similarity=similarity,
    )


def _identity() -> ProductIdentity:
    return ProductIdentity(
        brand="Milwaukee",
        manufacturer_part_number="48-20-5432",
        upc="045242315604",
        product_name="SDS-Max concrete core bit",
        product_category="concrete_core_bit",
        diameter_inches=4.0,
        overall_length_inches=11.375,
        shank_type="SDS-Max",
        identifiers_verified=True,
    )


def test_exact_match_when_part_or_upc_aligns_and_no_conflict():
    outcome = evaluate_match(
        identity=_identity(),
        comparable=_comp("Milwaukee 48-20-5432 SDS-Max core bit UPC 045242315604 4x11.4"),
        score_0_to_1=0.93,
        query="Milwaukee 48-20-5432",
    )

    assert outcome.decision == "exact_match"
    assert outcome.score >= 90
    assert outcome.conflict_reasons == []


def test_reject_on_conflicting_part_number():
    outcome = evaluate_match(
        identity=_identity(),
        comparable=_comp("Milwaukee 48-20-9999 SDS-Max core bit"),
        score_0_to_1=0.86,
        query="Milwaukee 48-20-5432",
    )

    assert outcome.decision == "rejected"
    assert any("part number" in reason.lower() for reason in outcome.conflict_reasons)


def test_reject_on_conflicting_upc():
    outcome = evaluate_match(
        identity=_identity(),
        comparable=_comp("Milwaukee SDS-Max core bit UPC 123456789013"),
        score_0_to_1=0.82,
        query="Milwaukee 045242315604",
    )

    assert outcome.decision == "rejected"
    assert any("upc" in reason.lower() for reason in outcome.conflict_reasons)


def test_related_product_on_shank_conflict():
    outcome = evaluate_match(
        identity=_identity(),
        comparable=_comp("Milwaukee 48-20-5432 SDS-Plus core bit"),
        score_0_to_1=0.8,
        query="Milwaukee SDS-Max core bit",
    )

    assert outcome.decision == "related_product"
    assert any("shank" in reason.lower() for reason in outcome.conflict_reasons)


def test_related_product_on_diameter_mismatch():
    outcome = evaluate_match(
        identity=_identity(),
        comparable=_comp("Milwaukee 48-20-5432 SDS-Max core bit 3x11"),
        score_0_to_1=0.78,
        query="Milwaukee 4 inch SDS-Max core bit",
    )

    assert outcome.decision in {"related_product", "rejected"}
    assert any("diameter" in reason.lower() for reason in outcome.conflict_reasons)
