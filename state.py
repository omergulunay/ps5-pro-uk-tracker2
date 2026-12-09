import json
import os
from datetime import datetime, timezone

VALID_STATUSES = {
    "IN_STOCK",
    "OUT_OF_STOCK",
    "PREORDER",
    "DISCONTINUED",
    "BLOCKED",
    "BOT_CHALLENGE",
    "UNCONFIRMED",
    "ERROR",
}


def make_key(store: str, model: str) -> str:
    return f"{store.strip()}|{model.strip()}"


def utc_now_str() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def normalize_entry(raw: dict) -> dict:
    status = raw.get("status", "UNCONFIRMED")
    if status not in VALID_STATUSES:
        status = "UNCONFIRMED"

    price = raw.get("price")
    if not isinstance(price, (int, float)) or isinstance(price, bool):
        price = None

    return {
        "status": status,
        "price": price,
        "url": raw.get("url", ""),
        "checked_at": raw.get("checked_at", ""),
    }


def load_state(path: str) -> dict[str, dict]:
    if not os.path.exists(path):
        return {}

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return {}

    if not isinstance(data, dict):
        return {}

    cleaned: dict[str, dict] = {}
    for key, value in data.items():
        if not isinstance(key, str) or not isinstance(value, dict):
            continue
        if "|" in key:
            cleaned[key.strip()] = normalize_entry(value)

    return cleaned


def save_state(path: str, state: dict[str, dict]) -> None:
    ordered = {k: state[k] for k in sorted(state.keys())}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(ordered, f, indent=2, ensure_ascii=False)
        f.write("\n")


def evaluate_transition(prev: dict | None, current: dict) -> str:
    curr_status = current["status"]
    if curr_status not in {"IN_STOCK", "PREORDER"}:
        return "NONE"

    if prev is None:
        return "ALERT_IN_STOCK"

    prev_status = prev.get("status")
    if prev_status in {"OUT_OF_STOCK", "DISCONTINUED"}:
        return "ALERT_IN_STOCK"

    if prev_status in {"BLOCKED", "BOT_CHALLENGE", "UNCONFIRMED", "ERROR"}:
        return "ALERT_RECOVERED"

    return "NONE"
