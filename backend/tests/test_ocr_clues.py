import asyncio

from app.research.ocr_clues import OcrClueExtractor


def test_extract_clues_from_text_finds_brand_and_model_codes():
    text = "Milwaukee M12 battery pack model 48-11-2401 REDLITHIUM"
    clues = OcrClueExtractor._extract_clues_from_text(text)

    assert "milwaukee" in clues
    assert "M12" in clues
    assert "48-11-2401" in clues


def test_extract_clues_uses_cache_for_repeated_image_url():
    extractor = OcrClueExtractor(cache_ttl_seconds=60)
    state = {"downloads": 0, "ocr": 0}

    async def _fake_download(_url: str) -> bytes:
        state["downloads"] += 1
        return b"bytes"

    def _fake_ocr(_bytes: bytes) -> str:
        state["ocr"] += 1
        return "Milwaukee 48-11-2401"

    extractor._download_image_bytes = _fake_download  # type: ignore[method-assign]
    extractor._run_ocr = _fake_ocr  # type: ignore[method-assign]

    first = asyncio.run(extractor.extract_clues("https://example.com/image.jpg"))
    second = asyncio.run(extractor.extract_clues("https://example.com/image.jpg"))

    assert first == second
    assert state["downloads"] == 1
    assert state["ocr"] == 1
