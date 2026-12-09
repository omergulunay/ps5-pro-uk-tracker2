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


def _map_availability(avail_str: str) -> str | None:
    s = (avail_str or "").lower()
    if "instock" in s or "in_stock" in s or "in stock" in s:
        return "IN_STOCK"
    if "preorder" in s or "pre_order" in s or "pre-order" in s:
        return "PREORDER"
    if "outofstock" in s or "out_of_stock" in s or "out of stock" in s:
        return "OUT_OF_STOCK"
    if "discontinued" in s:
        return "DISCONTINUED"
    return None


def _extract_from_json_ld(soup: BeautifulSoup) -> tuple[str | None, float | None]:
    for tag in soup.find_all("script", attrs={"type": re.compile(r"ld\+json", re.I)}):
        raw = tag.string or tag.get_text() or ""
        if not raw.strip():
            continue
        try:
            parsed = json.loads(raw)
        except Exception:
            continue

        for node in _walk_json(parsed):
            node_type = node.get("@type", "")
            if isinstance(node_type, list):
                node_type = " ".join(str(x) for x in node_type)
            if "product" not in str(node_type).lower():
                continue

            offers = node.get("offers", {})
            if isinstance(offers, list):
                offers = offers[0] if offers else {}
            if isinstance(offers, dict) and isinstance(offers.get("offers"), (list, dict)):
                nested = offers["offers"]
                offers = nested[0] if isinstance(nested, list) and nested else (nested if isinstance(nested, dict) else {})

            if not isinstance(offers, dict):
                continue

            raw_price = offers.get("price")
            if raw_price is None and isinstance(offers.get("priceSpecification"), dict):
                raw_price = offers["priceSpecification"].get("price")

            price = _validate_price(raw_price)
            status = _map_availability(str(offers.get("availability", "")))
            if status or price is not None:
                return status, price

    return None, None


def _extract_from_meta(soup: BeautifulSoup) -> tuple[str | None, float | None]:
    avail = None
    price = None
    for meta in soup.find_all("meta"):
        key = (meta.get("property") or meta.get("name") or meta.get("itemprop") or "").lower()
        content = (meta.get("content") or "").strip()
        if not key or not content:
            continue
        if key in {"product:availability", "availability"} and avail is None:
            avail = _map_availability(content)
        if key in {"product:price:amount", "og:price:amount", "price"} and price is None:
            price = _validate_price(content)
    return avail, price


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

    html_text = resp.text or ""
    soup = BeautifulSoup(html_text, "html.parser")
    title_text = (soup.title.string if soup.title and soup.title.string else "").lower()
    body_text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True)).lower()

    if (
        "pardon our interruption" in title_text
        or "access denied" in body_text
        or ("captcha" in body_text and len(body_text) < 4000)
    ):
        return {
            "status": "BOT_CHALLENGE",
            "price": None,
            "url": final_url,
            "checked_at": checked_at,
            "detail": "Bot doğrulama ekranı algılandı",
        }

    status, price = _extract_from_json_ld(soup)
    if status is None:
        meta_status, meta_price = _extract_from_meta(soup)
        status = status or meta_status
        price = price if price is not None else meta_price

    if status is None:
        if "out of stock" in body_text or "currently unavailable" in body_text or "sold out" in body_text:
            status = "OUT_OF_STOCK"
        else:
            status = "UNCONFIRMED"

    return {
        "status": status,
        "price": price,
        "url": final_url,
        "checked_at": checked_at,
        "detail": f"HTTP {resp.status_code}",
    }
