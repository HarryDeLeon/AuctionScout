from __future__ import annotations

import json
import re
from collections.abc import Iterator
from typing import Any

from bs4 import BeautifulSoup


def _json_objects(value: Any) -> Iterator[dict[str, Any]]:
    if isinstance(value, dict):
        yield value
        for nested in value.values():
            yield from _json_objects(nested)
    elif isinstance(value, list):
        for nested in value:
            yield from _json_objects(nested)


def _price_value(value: Any) -> float | None:
    if value is None:
        return None
    text = str(value).strip().replace(",", "")
    if not re.fullmatch(r"\d+(?:\.\d+)?", text):
        return None
    try:
        price = float(text)
    except ValueError:
        return None
    return price if price > 0 else None


def extract_structured_price(html: str) -> tuple[float | None, str]:
    soup = BeautifulSoup(html, "html.parser")

    for script in soup.select('script[type="application/ld+json"]'):
        try:
            data = json.loads(script.string or script.get_text())
        except (json.JSONDecodeError, TypeError):
            continue
        for item in _json_objects(data):
            item_types = item.get("@type", [])
            if isinstance(item_types, str):
                item_types = [item_types]
            if not any(str(item_type).lower() == "offer" for item_type in item_types):
                continue
            price = _price_value(item.get("price"))
            if price is not None:
                currency = str(item.get("priceCurrency") or "CAD").upper()
                return price, currency

    amount = soup.select_one('meta[property="product:price:amount"], meta[itemprop="price"]')
    if amount:
        price = _price_value(amount.get("content") or amount.get_text())
        if price is not None:
            currency_el = soup.select_one(
                'meta[property="product:price:currency"], meta[itemprop="priceCurrency"]'
            )
            currency = "CAD"
            if currency_el:
                currency = str(currency_el.get("content") or currency_el.get_text() or "CAD").upper()
            return price, currency

    return None, "CAD"