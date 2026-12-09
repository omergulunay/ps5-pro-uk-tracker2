from config import STORES, STATE_FILE
from checker import check_store
from notifier import send_telegram
from state import evaluate_transition, load_state, make_key, save_state


def main() -> None:
    prev_state = load_state(STATE_FILE)
    new_state: dict[str, dict] = dict(prev_state)
    alerts: list[str] = []

    for store_cfg in STORES:
        key = make_key(store_cfg["store"], store_cfg["model"])
        prev_entry = prev_state.get(key)
        check_res = check_store(store_cfg)

        entry_to_save = {
            "status": check_res["status"],
            "price": check_res["price"],
            "url": check_res["url"],
            "checked_at": check_res["checked_at"],
        }
        new_state[key] = entry_to_save

        transition = evaluate_transition(prev_entry, entry_to_save)
        price_str = f"£{entry_to_save['price']:.2f}" if entry_to_save["price"] is not None else "Fiyat doğrulanamadı"

        print(
            f"[{key}] -> {entry_to_save['status']} | {price_str} | "
            f"{check_res['detail']} | transition={transition}"
        )

        if transition in {"ALERT_IN_STOCK", "ALERT_RECOVERED"}:
            tag = "STOK AÇILDI" if transition == "ALERT_IN_STOCK" else "STOK / ERİŞİM YAKALANDI"
            alerts.append(
                f"• *{key}* ({tag})\n"
                f"  Durum: `{entry_to_save['status']}` | Fiyat: *{price_str}*\n"
                f"  {entry_to_save['url']}"
            )

    save_state(STATE_FILE, new_state)

    if alerts:
        msg = "🎮 *PS5 PRO UK STOK UYARISI*\n\n" + "\n\n".join(alerts)
        send_telegram(msg)
    else:
        print("[INFO] Yeni stok bildirimi gerektiren durum değişimi yok.")


if __name__ == "__main__":
    main()
