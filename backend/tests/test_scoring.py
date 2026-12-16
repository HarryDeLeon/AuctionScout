from app.research.scoring import ScoringContext, score_comparable
from app.research.sources.base import ComparableRecord


def _comp(title: str) -> ComparableRecord:
    return ComparableRecord(
        source="ebay_browse",
        title=title,
        price=100.0,
        currency="CAD",
        condition=None,
        url="https://example.com/item",
        image_url=None,
        listing_type="active_ask",
        similarity=0.5,
    )


def test_expected_part_number_improves_score():
    context = ScoringContext(
        title="Milwaukee SDS-Max core bit",
        description="",
        query="Milwaukee SDS-Max core bit",
        expected_part_number="48-20-5432",
    )

    with_part = score_comparable(context, _comp("Milwaukee core bit 48-20-5432"))
    without_part = score_comparable(context, _comp("Milwaukee core bit"))

    assert with_part > without_part


def test_shank_conflict_penalty_reduces_score():
    context = ScoringContext(
        title="Milwaukee SDS-Max core bit",
        description="",
        query="Milwaukee SDS-Max core bit",
        expected_shank_type="SDS-Max",
    )

    matching = score_comparable(context, _comp("Milwaukee SDS-Max concrete core bit"))
    conflicting = score_comparable(context, _comp("Milwaukee SDS-Plus concrete core bit"))

    assert matching > conflicting
