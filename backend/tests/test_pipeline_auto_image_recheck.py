import asyncio

from app.research.pipeline import ResearchPipeline
from app.research.sources.base import ComparableRecord


class _StubSource:
    def __init__(self, items: list[ComparableRecord]):
        self.items = items
        self.calls = 0
        self.source_name = "stub_source"

    async def search(self, query: str, use_image: bool = False, image_url: str | None = None, **kwargs) -> list[ComparableRecord]:
        self.calls += 1
        return self.items


def _comp(title: str, price: float, similarity: float, source: str = "stub") -> ComparableRecord:
    return ComparableRecord(
        source=source,
        title=title,
        price=price,
        currency="CAD",
        condition=None,
        url=f"https://example.com/{title}",
        image_url=None,
        listing_type="active_ask",
        similarity=similarity,
    )


def test_auto_image_recheck_runs_when_text_confidence_is_low(monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "enable_auto_image_recheck", True)
    monkeypatch.setattr(settings, "auto_image_recheck_confidence_threshold", 0.45)

    pipeline = ResearchPipeline()
    low_conf_text = _StubSource([_comp("text-only", 100.0, 0.3, source="text")])
    image_stub = _StubSource([_comp("Milwaukee M12 Battery image-hit", 120.0, 0.8, source="google_lens")])
    pipeline.text_sources = [low_conf_text]
    pipeline.image_sources = [image_stub]

    _, comps, agg, warning = asyncio.run(
        pipeline.run(
            title="Milwaukee Battery",
            description="",
            image_url="https://images.example.com/item.jpg",
        )
    )

    assert low_conf_text.calls >= 1
    assert image_stub.calls == 1
    assert len(comps) == 1
    assert comps[0].source == "google_lens"
    assert agg.sample_size >= 1
    assert warning is not None
    assert "Auto image recheck applied" in warning
    assert "Using image-search comparables" in warning


def test_auto_image_recheck_skips_when_text_confidence_is_high(monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "enable_auto_image_recheck", True)
    monkeypatch.setattr(settings, "auto_image_recheck_confidence_threshold", 0.45)

    pipeline = ResearchPipeline()
    high_conf_items = [
        _comp(f"Milwaukee M12 Battery 48-11-2401 listing {idx}", 100.0 + idx, 0.9, source="text")
        for idx in range(10)
    ]
    high_conf_text = _StubSource(high_conf_items)
    image_stub = _StubSource([_comp("image-hit", 120.0, 0.8, source="google_lens")])
    pipeline.text_sources = [high_conf_text]
    pipeline.image_sources = [image_stub]

    _, comps, agg, warning = asyncio.run(
        pipeline.run(
            title="Milwaukee Battery",
            description="",
            image_url="https://images.example.com/item.jpg",
        )
    )

    assert high_conf_text.calls >= 1
    assert image_stub.calls == 0
    assert len(comps) == 10
    assert agg.sample_size == 10
    assert warning is None or "normalized to CAD" in warning


def test_auto_image_recheck_runs_for_six_irrelevant_piano_results(monkeypatch):
    from app.config import settings
    from app.research import pipeline as pipeline_module

    monkeypatch.setattr(settings, "enable_auto_image_recheck", True)
    monkeypatch.setattr(settings, "enable_ocr_clues", False)
    monkeypatch.setattr(settings, "auto_image_recheck_confidence_threshold", 0.45)
    monkeypatch.setattr(
        pipeline_module,
        "score_comparable",
        lambda context, item: 0.8 if item.source == "google_lens" else 0.2,
    )

    pipeline = ResearchPipeline()
    pipeline.text_sources = [_StubSource([
        _comp(f"Unrelated piano result {index}", 100.0 + index, 0.2, source="duckduckgo_price")
        for index in range(6)
    ])]
    piano = _comp("Yamaha Clavinova CVP-208 digital piano", 900.0, 0.8, source="google_lens")
    piano.url = "https://www.ebay.com/itm/168181109662"
    image_source = _StubSource([piano])
    pipeline.image_sources = [image_source]

    _, comparables, _, _ = asyncio.run(pipeline.run(
        title="HIGH END YAMAHA CLAVINOVA CVP-208 DIGITAL PIANO - GOOD WORKING CONDITION",
        description=None,
        image_url="https://images.example.com/piano.jpg",
    ))

    assert image_source.calls == 1
    assert [item.url for item in comparables] == ["https://www.ebay.com/itm/168181109662"]


def test_pipeline_dedupes_same_listing_across_query_variants(monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "enable_auto_image_recheck", False)

    pipeline = ResearchPipeline()
    shared = _comp("Milwaukee M12 Battery 48-11-2401", 59.99, 0.2, source="ebay_web_fallback")
    shared.url = "https://www.ebay.ca/itm/123456"

    source = _StubSource([shared])
    pipeline.text_sources = [source]
    pipeline.image_sources = []

    _, comps, agg, warning = asyncio.run(
        pipeline.run(
            title="Milwaukee M12 RedLithium Battery 48-11-2401",
            description="Genuine battery",
        )
    )

    assert source.calls >= 2
    assert len(comps) == 1
    assert comps[0].similarity > 0.2
    assert agg.sample_size == 1
    assert warning is None or "normalized to CAD" in warning


def test_pipeline_uses_ocr_clues_to_expand_explicit_query(monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "enable_auto_image_recheck", False)

    pipeline = ResearchPipeline()
    source = _StubSource([_comp("Milwaukee M12 Battery 48-11-2401", 89.0, 0.2, source="text")])
    pipeline.text_sources = [source]
    pipeline.image_sources = []

    async def _fake_extract(_image_url: str | None):
        return ["milwaukee", "48-11-2401"]

    pipeline.ocr_extractor.extract_clues = _fake_extract  # type: ignore[method-assign]

    _, comps, _, warning = asyncio.run(
        pipeline.run(
            title="Cordless battery",
            description="",
            query="battery pack",
            image_url="https://example.com/image.jpg",
        )
    )

    assert source.calls == 2
    assert len(comps) == 1
    assert warning is not None
    assert "OCR clues applied" in warning


def test_pipeline_skips_ocr_when_disabled(monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "enable_auto_image_recheck", False)
    monkeypatch.setattr(settings, "enable_ocr_clues", False)

    pipeline = ResearchPipeline()
    source = _StubSource([_comp("Battery listing", 50.0, 0.2, source="text")])
    pipeline.text_sources = [source]
    pipeline.image_sources = []

    state = {"called": False}

    async def _raise_if_called(_image_url: str | None):
        state["called"] = True
        raise RuntimeError("Should not run")

    pipeline.ocr_extractor.extract_clues = _raise_if_called  # type: ignore[method-assign]

    _, comps, _, warning = asyncio.run(
        pipeline.run(
            title="Cordless battery",
            description="",
            query="battery pack",
            image_url="https://example.com/image.jpg",
        )
    )

    assert state["called"] is False
    assert len(comps) == 1
    assert warning is None or "normalized to CAD" in warning


def test_pipeline_prefers_image_results_when_text_is_weak(monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "enable_auto_image_recheck", False)

    pipeline = ResearchPipeline()
    text_source = _StubSource(
        [
            _comp("Mastercraft Maximum Table Saw with Stand", 499.0, 0.2, source="duckduckgo_price"),
            _comp("Marketplace listing", 450.0, 0.2, source="duckduckgo_price"),
        ]
    )
    image_source = _StubSource(
        [
            _comp("Mastercraft Maximum Rolling Tool Chest Combo with Assorted Tools", 320.0, 0.2, source="google_lens"),
        ]
    )
    pipeline.text_sources = [text_source]
    pipeline.image_sources = [image_source]

    _, comps, _, warning = asyncio.run(
        pipeline.run(
            title="Mastercraft Maximum Rolling Tool Chest Combo with Assorted Tools",
            description="Tool chest with assorted tools",
            use_image=True,
            image_url="https://images.example.com/item.jpg",
        )
    )

    assert len(comps) == 1
    assert comps[0].source == "google_lens"
    assert warning is not None
    assert "Using image-search comparables" in warning


def test_pipeline_keeps_text_results_when_stronger_than_image(monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "enable_auto_image_recheck", False)

    pipeline = ResearchPipeline()
    text_source = _StubSource(
        [
            _comp("Milwaukee M12 Battery 48-11-2401", 89.0, 0.2, source="ebay_web_fallback"),
            _comp("Milwaukee M12 RedLithium Battery 48-11-2401", 92.0, 0.2, source="ebay_web_fallback"),
        ]
    )
    image_source = _StubSource(
        [
            _comp("Red tool battery pack", 180.0, 0.2, source="google_lens"),
        ]
    )
    pipeline.text_sources = [text_source]
    pipeline.image_sources = [image_source]

    _, comps, _, warning = asyncio.run(
        pipeline.run(
            title="Milwaukee M12 RedLithium Battery 48-11-2401",
            description="",
            use_image=True,
            image_url="https://images.example.com/item.jpg",
        )
    )

    assert len(comps) == 2
    assert all(comp.source == "ebay_web_fallback" for comp in comps)
    assert warning is None or "normalized to CAD" in warning


def test_pipeline_assigns_deterministic_match_decisions(monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "enable_auto_image_recheck", False)

    pipeline = ResearchPipeline()
    match_item = _comp("Milwaukee 48-20-5432 SDS-Max concrete core bit 4x11", 89.0, 0.2, source="ebay_browse")
    reject_item = _comp("Milwaukee 48-20-9999 SDS-Plus concrete core bit 4x11", 79.0, 0.2, source="ebay_browse")
    match_item.url = "https://example.com/match-item"
    reject_item.url = "https://example.com/reject-item"

    source = _StubSource([match_item, reject_item])
    pipeline.text_sources = [source]
    pipeline.image_sources = []

    _, comps, _, _ = asyncio.run(
        pipeline.run(
            title="Milwaukee SDS-Max concrete core bit 48-20-5432 4x11",
            description="",
        )
    )

    assert len(comps) >= 1
    assert all(comp.match_decision != "pending" for comp in comps)
    assert any(comp.match_decision in {"strong_comparable", "exact_match", "possible_comparable", "rejected", "related_product"} for comp in comps)


def test_pipeline_populates_price_type_and_normalized_amount(monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "enable_auto_image_recheck", False)
    monkeypatch.setattr(settings, "usd_to_cad_rate", 1.4)

    pipeline = ResearchPipeline()
    source = _StubSource([_comp("NEW Milwaukee SDS-Max bit", 100.0, 0.2, source="ebay_browse")])
    source.items[0].currency = "USD"
    source.items[0].listing_type = "retail"
    pipeline.text_sources = [source]
    pipeline.image_sources = []

    _, comps, _agg, warning = asyncio.run(
        pipeline.run(
            title="Milwaukee SDS-Max bit",
            description="",
        )
    )

    assert len(comps) == 1
    assert comps[0].price_type in {"new_retail_asking", "used_asking", "unknown"}
    assert comps[0].normalized_price_cad == 140.0
    assert comps[0].fx_rate == 1.4
    assert warning is not None
    assert "normalized to CAD" in warning
