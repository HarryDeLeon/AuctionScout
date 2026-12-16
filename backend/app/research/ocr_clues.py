from __future__ import annotations

import re
import time
from io import BytesIO

import httpx


class OcrClueExtractor:
    def __init__(
        self,
        timeout_seconds: float = 12.0,
        cache_ttl_seconds: int = 900,
        cache_max_entries: int = 512,
        tesseract_cmd: str | None = None,
    ) -> None:
        self.timeout_seconds = timeout_seconds
        self.cache_ttl_seconds = cache_ttl_seconds
        self.cache_max_entries = cache_max_entries
        self.tesseract_cmd = tesseract_cmd
        self._cache: dict[str, tuple[float, list[str]]] = {}

    def _get_cached(self, image_url: str) -> list[str] | None:
        if self.cache_ttl_seconds <= 0:
            return None
        cached = self._cache.get(image_url)
        if not cached:
            return None
        expires_at, clues = cached
        if time.monotonic() >= expires_at:
            self._cache.pop(image_url, None)
            return None
        return list(clues)

    def _set_cached(self, image_url: str, clues: list[str]) -> None:
        if self.cache_ttl_seconds <= 0:
            return
        if self.cache_max_entries > 0 and len(self._cache) >= self.cache_max_entries:
            oldest_key = next(iter(self._cache), None)
            if oldest_key:
                self._cache.pop(oldest_key, None)
        self._cache[image_url] = (time.monotonic() + self.cache_ttl_seconds, list(clues))

    async def _download_image_bytes(self, image_url: str) -> bytes:
        async with httpx.AsyncClient(timeout=self.timeout_seconds, follow_redirects=True) as client:
            response = await client.get(image_url)
            response.raise_for_status()
            return response.content

    def _run_ocr(self, image_bytes: bytes) -> str:
        from PIL import Image
        import pytesseract

        if self.tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = self.tesseract_cmd
        image = Image.open(BytesIO(image_bytes))
        return pytesseract.image_to_string(image)

    @staticmethod
    def _extract_clues_from_text(text: str, max_clues: int = 6) -> list[str]:
        if not text:
            return []
        normalized = re.sub(r"\s+", " ", text).strip()
        if not normalized:
            return []

        model_codes = {
            token.upper()
            for token in re.findall(r"\b(?:[A-Za-z]{1,4}[A-Za-z0-9]*|[A-Za-z0-9]{2,})(?:-[A-Za-z0-9]{1,})*\b", normalized)
            if any(ch.isdigit() for ch in token)
        }
        brands = {
            token.lower()
            for token in re.findall(r"\b(?:milwaukee|dewalt|makita|bosch|ryobi|ridgid|craftsman|snap[- ]?on)\b", normalized, flags=re.IGNORECASE)
        }

        clues: list[str] = []
        for brand in sorted(brands):
            clues.append(brand.replace(" ", "-"))
        for code in sorted(model_codes):
            clues.append(code)

        # Add short alphanumeric tokens that can still be useful identifiers.
        other_tokens = [
            token
            for token in re.findall(r"\b[A-Za-z0-9]{3,}\b", normalized)
            if any(ch.isdigit() for ch in token)
        ]
        for token in other_tokens:
            upper = token.upper()
            if upper not in model_codes and upper not in clues:
                clues.append(upper)

        deduped: list[str] = []
        seen: set[str] = set()
        for clue in clues:
            key = clue.lower()
            if key in seen:
                continue
            seen.add(key)
            deduped.append(clue)
            if len(deduped) >= max_clues:
                break
        return deduped

    async def extract_clues(self, image_url: str | None) -> list[str]:
        if not image_url or not image_url.lower().startswith(("http://", "https://")):
            return []

        cached = self._get_cached(image_url)
        if cached is not None:
            return cached

        try:
            image_bytes = await self._download_image_bytes(image_url)
        except Exception:
            return []

        try:
            text = self._run_ocr(image_bytes)
        except Exception:
            return []
        clues = self._extract_clues_from_text(text)
        self._set_cached(image_url, clues)
        return clues
