import json
import re
import requests
from bs4 import BeautifulSoup

from config import HEADERS, MAX_CONSOLE_PRICE, MIN_CONSOLE_PRICE, REQUEST_TIMEOUT
from state import utc_now_str


def _walk_json(obj):
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            yield from _walk_json(v)
    elif isinstance(obj, list):
        for item in obj:
            yield from _walk_json(item)


def _validate_price(raw_price) -> float | None:
    if raw_price is None or isinstance(raw_price, bool):
        return None
    cleaned = re.sub(r"[^\d.]", "", str(raw_price).replace(",", ""))
    if not cleaned:
        return None
    try:
        val = float(cleaned)
    except ValueError:
        return None
    if MIN_CONSOLE_PRICE <= val <= MAX_CONSOLE_PRICE:
        return round(val, 2)
    return None


def _extract_ps_direct_json_ld(soup: BeautifulSoup) -> tuple[str | None, float | None]:
    found_status = None
    found_price = None

    for tag in soup.find_all("script", attrs={"type": re.compile(r"ld\+json", re.I)}):
        raw = tag.string or tag.get_text() or ""
        if not raw.strip():
            continue
        try:
            parsed = json.loads(raw)
        except Exception:
            continue

        for node in _walk_json(parsed):
            node_type = str(node.get("@type", "")).lower()
            if "product" not in node_type:
                continue

            name = str(node.get("name", "")).lower()
            if name and "ps5 pro" not in name and "playstation 5 pro" not in name:
                continue

            offers = node.get("offers", {})
            if isinstance(offers, list):
                offers = offers[0] if offers else {}
            if not isinstance(offers, dict):
                continue

            raw_price = offers.get("price")
            if raw_price is None and isinstance(offers.get("priceSpecification"), dict):
                raw_price = offers["priceSpecification"].get("price")

            price = _validate_price(raw_price)
            if price is not None:
                found_price = price

            avail = str(offers.get("availability", "")).lower()
            if "outofstock" in avail or "out_of_stock" in avail:
                found_status = "OUT_OF_STOCK"
            elif "preorder" in avail:
                found_status = "PREORDER"
            elif "instock" in avail or "in_stock" in avail:
                found_status = "IN_STOCK"

    return found_status, found_price


def check_store(store_cfg: dict) -> dict:
    url = store_cfg["url"]
    checked_at = utc_now_str()

    try:
        resp = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT, allow_redirects=True)
    except requests.RequestException as exc:
        return {
            "status": "ERROR",
            "price": None,
            "url": url,
            "checked_at": checked_at,
            "detail": f"Bağlantı hatası: {type(exc).__name__}",
        }

    final_url = resp.url or url

    if resp.status_code in {401, 403, 429}:
        return {
            "status": "BLOCKED",
            "price": None,
            "url": final_url,
            "checked_at": checked_at,
            "detail": f"HTTP {resp.status_code}",
        }

    if resp.status_code >= 500:
        return {
            "status": "ERROR",
            "price": None,
            "url": final_url,
            "checked_at": checked_at,
            "detail": f"Sunucu hatası HTTP {resp.status_code}",
        }

    soup = BeautifulSoup(resp.text or "", "html.parser")
    body_text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True)).lower()

    if "ps5 pro" not in body_text and "playstation 5 pro" not in body_text:
        return {
            "status": "UNCONFIRMED",
            "price": None,
            "url": final_url,
            "checked_at": checked_at,
            "detail": "Sayfa içeriğinde PS5 Pro doğrulanamadı",
        }

    status, price = _extract_ps_direct_json_ld(soup)

    if price is None:
        price_matches = re.findall(r"£\s*([\d,]+(?:\.\d{2})?)", body_text)
        for m in price_matches:
            valid = _validate_price(m)
            if valid is not None:
                price = valid
                break

    oos_phrases = (
        "not available for purchase",
        "currently out of stock",
        "out of stock",
        "temporarily out of stock",
        "sold out",
    )
    if any(phrase in body_text for phrase in oos_phrases):
        status = "OUT_OF_STOCK"

    if status is None:
        buy_phrases = (
            "add to cart",
            "add to bag",
            "buy now",
            "pre-order",
            "in stock",
        )
        if any(phrase in body_text for phrase in buy_phrases):
            status = "IN_STOCK"
        else:
            status = "UNCONFIRMED"

    return {
        "status": status,
        "price": price,
        "url": final_url,
        "checked_at": checked_at,
        "detail": f"HTTP {resp.status_code}",
    }
