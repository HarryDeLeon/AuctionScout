from app.research.query_builder import build_queries


def test_build_queries_returns_multiple_deterministic_variants():
    queries, is_bulk = build_queries(
        title="Milwaukee M12 RedLithium Battery 48-11-2401",
        description="As is, lot 12, no reserve",
    )

    assert is_bulk is False
    assert len(queries) >= 2
    assert queries[0].startswith("Milwaukee M12 RedLithium Battery")
    assert len({q.lower() for q in queries}) == len(queries)


def test_build_queries_detects_bulk():
    queries, is_bulk = build_queries(
        title="Mixed lot of drill bits",
        description="Box of assorted bits",
    )

    assert is_bulk is True
    assert len(queries) >= 1


def test_build_queries_includes_extra_clue_terms():
    queries, _ = build_queries(
        title="Cordless drill",
        description="Used but works",
        extra_terms=["DCD771", "dewalt"],
    )

    joined = " | ".join(queries).lower()
    assert "dcd771" in joined
    assert "dewalt" in joined


def test_build_queries_includes_identity_terms_variant():
    queries, _ = build_queries(
        title="SDS core bit",
        description="",
        identity_terms=["Milwaukee", "48-20-5432", "045242315604"],
    )

    joined = " | ".join(queries).lower()
    assert "48-20-5432" in joined
    assert "045242315604" in joined


def test_build_queries_adds_identifier_focused_variant():
    queries, _ = build_queries(
        title="HIGH END Milwaukee M12 battery - good working condition",
        description="",
        identity_terms=["Milwaukee", "48-11-2401"],
    )

    assert "Milwaukee 48-11-2401" in queries
