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
    s = re.sub(r"\s+", " ", (avail_str or "").lower()).strip()
    if not s:
        return None

    # Önce stokta yok / tükendi / ön sipariş ifadelerini kontrol et
    if (
        "outofstock" in s
        or "out_of_stock" in s
        or "out of stock" in s
        or "sold out" in s
        or "soldout" in s
        or "currently unavailable" in s
        or "unavailable" in s
        or "discontinued" in s
    ):
        if "discontinued" in s:
            return "DISCONTINUED"
        return "OUT_OF_STOCK"

    if "preorder" in s or "pre_order" in s or "pre-order" in s or "pre order" in s:
        return "PREORDER"

    # Yalnızca net "in stock" / "instock" ifadelerini kabul et
    if re.search(r"\b(in[_\s-]?stock)\b", s):
        return "IN_STOCK"

    return None


def _extract_from_json_ld(soup: BeautifulSoup) -> tuple[str | None, float | None]:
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
            node_type = node.get("@type", "")
            if isinstance(node_type, list):
                node_type = " ".join(str(x) for x in node_type)
            if "product" not in str(node_type).lower():
                continue

            offers_list = node.get("offers", [])
            if isinstance(offers_list, dict):
                if isinstance(offers_list.get("offers"), list):
                    offers_list = offers_list["offers"]
                else:
                    offers_list = [offers_list]
            elif not isinstance(offers_list, list):
                offers_list = []

            for offers in offers_list:
                if not isinstance(offers, dict):
                    continue

                raw_price = offers.get("price")
                if raw_price is None and isinstance(offers.get("priceSpecification"), dict):
                    raw_price = offers["priceSpecification"].get("price")

                price = _validate_price(raw_price)
                status = _map_availability(str(offers.get("availability", "")))

                # Eğer herhangi bir offer net OUT_OF_STOCK diyorsa öncelik ver
                if status == "OUT_OF_STOCK":
                    return "OUT_OF_STOCK", price if price is not None else found_price

                if status and found_status is None:
                    found_status = status
                if price is not None and found_price is None:
                    found_price = price

    return found_status, found_price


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


def _extract_valid_prices_from_text(body_text: str) -> list[float]:
    matches = re.findall(r"£\s*([\d,]+(?:\.\d{2})?)", body_text)
    prices: list[float] = []
    for m in matches:
        p = _validate_price(m)
        if p is not None:
            prices.append(p)
    return prices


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

    if price is None:
        text_prices = _extract_valid_prices_from_text(body_text)
        if text_prices:
            price = text_prices[0]

    # Metinde açık "stokta yok" ifadesi varsa IN_STOCK sayma
    has_oos_text = (
        "out of stock" in body_text
        or "currently unavailable" in body_text
        or "sold out" in body_text
        or "temporarily out of stock" in body_text
    )

    if has_oos_text and status == "IN_STOCK":
        status = "OUT_OF_STOCK"

    if status is None:
        if has_oos_text:
            status = "OUT_OF_STOCK"
        else:
            status = "UNCONFIRMED"

    detail = f"HTTP {resp.status_code}"
    if status == "UNCONFIRMED" and "ps5 pro" not in body_text:
        detail += " (sayfada PS5 Pro geçmiyor / ana veya kategori URL)"

    return {
        "status": status,
        "price": price,
        "url": final_url,
        "checked_at": checked_at,
        "detail": detail,
    }
