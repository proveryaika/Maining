import time, json, ssl, http.client, random, re
import mining_db

BOT_TOKEN = "1780244111:6Xt4lMNgrg2sMbxHEfQ3tqAQRJ8Clmjoj6t"
PG_HOST = "".join(["my-peargram-bot", ".duckdns.org"])
BOT_PATH = f"/bot{BOT_TOKEN}"
WEBAPP_URL = "https://github.ioMaining/"

SSL_CTX = ssl._create_unverified_context()
_conn = None
SEEN_CQ = set()

def pg_call(method, data=None):
    global _conn
    if data and isinstance(data.get("text"), str):
        data = dict(data)
        data["text"] = data["text"].replace("**", "").replace("`", "")
    body = json.dumps(data or {}).encode("utf-8")
    headers = {"Content-Type": "application/json", "Host": PG_HOST, "Connection": "keep-alive"}
    req_timeout = 25 if method == "getUpdates" else 8
    for attempt in range(2):
        try:
            if _conn is None:
                _conn = http.client.HTTPSConnection(PG_HOST, timeout=req_timeout, context=SSL_CTX)
            _conn.request("POST", f"{BOT_PATH}/{method}", body=body, headers=headers)
            resp = _conn.getresponse()
            raw = resp.read().decode("utf-8", "ignore").strip()
            if not raw:
                return {"ok": False, "result": []}
            return json.loads(raw)
        except Exception:
            try:
                if _conn:
                    _conn.close()
            except Exception:
                pass
            _conn = None
            if attempt == 1:
                return {"ok": False, "result": []}

def main_keyboard():
    return {
        "inline_keyboard": [
            [{"text": "⛏ Собрать намайненное", "callback_data": "m_collect"}],
            [{"text": "🖥 Магазин CPU/GPU", "callback_data": "m_shop"}, {"text": "⚡ Улучшения", "callback_data": "m_upg"}],
            [{"text": "💱 Криптобиржа", "callback_data": "m_exch"}, {"text": "🔄 Сменить монету", "callback_data": "m_coin"}],
            [{"text": "🎁 Бонус (6ч)", "callback_data": "m_bonus"}, {"text": "🏆 Топ майнеров", "callback_data": "m_top"}]
        ]
    }

def render_farm(p):
    coin, pend, mins = mining_db.pending_crypto(p)
    c_info = mining_db.COINS[coin]
    w = p.get("wallet", {})
    rigs_cnt = sum(int(v) for v in p.get("rigs", {}).values())
    return (
        f"⛏ Крипто-ферма — {p['first_name']}\n\n"
        f"💵 Баланс: {round(float(p.get('balance', 0)), 2)} $\n"
        f"⚡ Хешрейт фермы: {p.get('hashrate', 10)} MH/s (Оборудования: {rigs_cnt} шт.)\n"
        f"🎯 Добывается: {c_info['emoji']} {c_info['name']} ({coin})\n"
        f"⏳ Накоплено ({mins} мин.): {pend} {coin}\n\n"
        f"💼 Крипто-кошелёк:\n"
        f"• ₿ BTC: {round(w.get('BTC', 0), 6)}\n"
        f"• Ξ ETH: {round(w.get('ETH', 0), 5)}\n"
        f"• 💎 TON: {round(w.get('TON', 0), 3)}\n"
        f"• 🐕 DOGE: {round(w.get('DOGE', 0), 2)}"
    )

def render_shop(p):
    lines = [f"🖥 Магазин процессоров и видеокарт (Баланс: {round(float(p.get('balance', 0)), 2)} $):\n"]
    btns = []
    for r in mining_db.RIGS:
        owned = int(p.get("rigs", {}).get(str(r["id"]), 0))
        price = int(r["price"] * (1.25 ** owned))
        lines.append(f"{r['id']}. {r['emoji']} {r['name']} (+{r['hash']} MH/s) — {price} $ [Есть: {owned}]")
        btns.append([{"text": f"Купить {r['name']} ({price} $)", "callback_data": f"buy_rig|{r['id']}"}])
    btns.append([{"text": "🔙 Назад к ферме", "callback_data": "m_home"}])
    return "\n".join(lines), {"inline_keyboard": btns}

def render_upgrades(p):
    lines = [f"⚡ Улучшения и разгон фермы (Баланс: {round(float(p.get('balance', 0)), 2)} $):\n"]
    btns = []
    for u in mining_db.UPGRADES:
        lvl = int(p.get("upgrades", {}).get(u["key"], 0))
        price = int(u["base_price"] * (u["mult"] ** lvl))
        lines.append(f"{u['emoji']} {u['name']} [Ур. {lvl}] — {u['bonus_txt']} ({price} $)")
        btns.append([{"text": f"Улучшить {u['name']} ({price} $)", "callback_data": f"buy_upg|{u['key']}"}])
    btns.append([{"text": "🔙 Назад к ферме", "callback_data": "m_home"}])
    return "\n".join(lines), {"inline_keyboard": btns}

def render_exchange(p):
    prices = mining_db.get_prices()
    ai_lvl = int(p.get("upgrades", {}).get("ai", 0))
    bonus_mult = 1.0 + ai_lvl * 0.10
    w = p.get("wallet", {})
    lines = [f"💱 Живая Криптобиржа (Бонус ИИ-трейдера: +{ai_lvl * 10}%):\n"]
    btns = []
    for sym, info in mining_db.COINS.items():
        cur_p = round(prices[sym] * bonus_mult, 4 if prices[sym] < 10 else 2)
        amt = float(w.get(sym, 0))
        usd_val = round(amt * cur_p, 2)
        lines.append(f"• {info['emoji']} {sym}: {cur_p} $ | У тебя: {round(amt, 5)} {sym} (~{usd_val} $)")
        if usd_val >= 0.01:
            btns.append([{"text": f"Продать {sym} за {usd_val} $", "callback_data": f"sell|{sym}"}])
    btns.append([{"text": "💰 Продать ВСЮ крипту", "callback_data": "sell|ALL"}])
    btns.append([{"text": "🔙 Назад к ферме", "callback_data": "m_home"}])
    return "\n".join(lines), {"inline_keyboard": btns}
def handle_action(p, action):
    now = time.time()
    if action == "m_home":
        return render_farm(p), main_keyboard(), None
    if action == "m_collect":
        coin, pend, _ = mining_db.pending_crypto(p)
        if pend <= 0:
            return render_farm(p), main_keyboard(), "⏳ Пока нечего собирать — подожди хотя бы минуту!"
        w = p.setdefault("wallet", {"BTC": 0.0, "ETH": 0.0, "TON": 0.0, "DOGE": 0.0})
        w[coin] = round(float(w.get(coin, 0)) + pend, 6)
        p["last_collect"] = now
        mining_db.save_player(p)
        return render_farm(p), main_keyboard(), f"⛏ Собрано: +{pend} {coin}!"
    if action == "m_coin":
        order = ["TON", "DOGE", "ETH", "BTC"]
        cur = p.get("active_coin", "TON")
        nxt = order[(order.index(cur) + 1) % len(order)] if cur in order else "TON"
        p["active_coin"] = nxt
        p["last_collect"] = now
        mining_db.save_player(p)
        return render_farm(p), main_keyboard(), f"🎯 Теперь добывается {mining_db.COINS[nxt]['name']} ({nxt})!"
    if action == "m_shop":
        t, kb = render_shop(p)
        return t, kb, None
    if action == "m_upg":
        t, kb = render_upgrades(p)
        return t, kb, None
    if action == "m_exch":
        t, kb = render_exchange(p)
        return t, kb, None
    if action.startswith("buy_rig|"):
        rid = int(action.split("|")[1])
        rig = next((r for r in mining_db.RIGS if r["id"] == rid), None)
        if not rig:
            return render_farm(p), main_keyboard(), "Товар не найден"
        owned = int(p.get("rigs", {}).get(str(rid), 0))
        price = int(rig["price"] * (1.25 ** owned))
        if float(p.get("balance", 0)) < price:
            t, kb = render_shop(p)
            return t, kb, f"💵 Не хватает средств! Нужно {price} $"
        p["balance"] = round(float(p["balance"]) - price, 2)
        p.setdefault("rigs", {})[str(rid)] = owned + 1
        mining_db.save_player(p)
        t, kb = render_shop(p)
        return t, kb, f"✅ Куплено: {rig['name']} (+{rig['hash']} MH/s)!"
    if action.startswith("buy_upg|"):
        ukey = action.split("|")[1]
        upg = next((u for u in mining_db.UPGRADES if u["key"] == ukey), None)
        if not upg:
            return render_farm(p), main_keyboard(), "Улучшение не найдено"
        lvl = int(p.get("upgrades", {}).get(ukey, 0))
        price = int(upg["base_price"] * (upg["mult"] ** lvl))
        if float(p.get("balance", 0)) < price:
            t, kb = render_upgrades(p)
            return t, kb, f"💵 Не хватает средств! Нужно {price} $"
        p["balance"] = round(float(p["balance"]) - price, 2)
        p.setdefault("upgrades", {})[ukey] = lvl + 1
        mining_db.save_player(p)
        t, kb = render_upgrades(p)
        return t, kb, f"⚡ {upg['name']} прокачано до Ур. {lvl + 1}!"
    if action.startswith("sell|"):
        sym = action.split("|")[1]
        prices = mining_db.get_prices()
        bonus_mult = 1.0 + int(p.get("upgrades", {}).get("ai", 0)) * 0.10
        w = p.setdefault("wallet", {})
        gained = 0.0
        targets = list(mining_db.COINS.keys()) if sym == "ALL" else [sym]
        for s in targets:
            amt = float(w.get(s, 0))
            if amt > 0 and s in prices:
                gained += amt * prices[s] * bonus_mult
                w[s] = 0.0
        gained = round(gained, 2)
        if gained <= 0:
            t, kb = render_exchange(p)
            return t, kb, "💼 В кошельке пусто — сначала собери намайненное!"
        p["balance"] = round(float(p.get("balance", 0)) + gained, 2)
        p["total_earned"] = round(float(p.get("total_earned", 0)) + gained, 2)
        mining_db.save_player(p)
        t, kb = render_exchange(p)
        return t, kb, f"💰 Продано на +{gained} $!"
    if action == "m_bonus":
        wait = int(21600 - (now - float(p.get("last_bonus", 0))))
        if wait > 0:
            return render_farm(p), main_keyboard(), f"⏳ Бонус будет доступен через {wait // 3600} ч. {(wait % 3600) // 60} мин."
        p["last_bonus"] = now
        prize = random.randint(150, 600) + int(p.get("hashrate", 10) * 1.5)
        p["balance"] = round(float(p.get("balance", 0)) + prize, 2)
        p["total_earned"] = round(float(p.get("total_earned", 0)) + prize, 2)
        mining_db.save_player(p)
        return render_farm(p), main_keyboard(), f"🎁 Ежедневный кейс майнера: +{prize} $!"
    if action == "m_top":
        db = mining_db.load_db()
        plist = sorted(db.get("players", {}).values(), key=lambda x: float(x.get("balance", 0)), reverse=True)[:10]
        lines = ["🏆 Топ крипто-магнатов:\n"]
        for i, pl in enumerate(plist, 1):
            tag = f"@{pl['username']}" if pl.get("username") else pl.get("first_name", "Майнер")
            lines.append(f"{i}. {tag} — {round(float(pl.get('balance', 0)), 2)} $ ({pl.get('hashrate', 10)} MH/s)")
        return "\n".join(lines), {"inline_keyboard": [[{"text": "🔙 Назад к ферме", "callback_data": "m_home"}]]}, None
    return render_farm(p), main_keyboard(), None

def run():
    try:
        pg_call("deleteWebhook", {"drop_pending_updates": False})
        pg_call("setChatMenuButton", {"menu_button": {"type": "web_app", "text": "Майнинг-Ферма", "web_app": {"url": WEBAPP_URL}}})
    except Exception:
        pass
    try:
        me = pg_call("getMe").get("result", {})
        print(f"Симулятор майнинга @{me.get('username')} (ID: {me.get('id')}) запущен!", flush=True)
    except Exception:
        pass

    offset = 0
    while True:
        try:
            upd = pg_call("getUpdates", {"offset": offset, "timeout": 15})
            for item in upd.get("result", []):
                offset = item["update_id"] + 1
                cq = item.get("callback_query")
                if cq:
                    cq_id = str(cq.get("id") or "")
                    if cq_id in SEEN_CQ:
                        continue
                    SEEN_CQ.add(cq_id)
                    if len(SEEN_CQ) > 400:
                        SEEN_CQ.clear()
                    c_from = cq.get("from") or {}
                    c_msg = cq.get("message") or {}
                    c_chat = (c_msg.get("chat") or {}).get("id")
                    c_mid = c_msg.get("message_id") or c_msg.get("id")
                    p = mining_db.get_player(c_from.get("id", 0), c_from.get("first_name") or "Майнер", c_from.get("username") or "")
                    txt, kb, toast = handle_action(p, str(cq.get("data") or "m_home"))
                    try:
                        pg_call("answerCallbackQuery", {"callback_query_id": cq_id, "text": toast or ""})
                    except Exception:
                        pass
                    if c_chat and c_mid:
                        pg_call("editMessageText", {"chat_id": c_chat, "message_id": c_mid, "text": txt, "reply_markup": kb})
                    continue

                msg = item.get("message") or {}
                chat = msg.get("chat") or {}
                chat_id = chat.get("id")
                sender = msg.get("from") or {}
                if not chat_id or sender.get("is_bot"):
                    continue
                text = str(msg.get("text") or "").strip()
                low = text.lower()
                if not text:
                    continue
                p = mining_db.get_player(sender["id"], sender.get("first_name") or "Майнер", sender.get("username") or "")

                if low.startswith("/start") or low in ("ферма", "майнинг", "профиль", "меню"):
                    if chat.get("type") == "private":
                        pg_call("sendMessage", {
                            "chat_id": chat_id,
                            "text": "⛏ Добро пожаловать в Симулятор Майнинга!\nОткрывай красивое веб-приложение кнопкой внизу или управляй фермой прямо здесь:",
                            "reply_markup": {
                                "keyboard": [[{"text": "⛏ Открыть Майнинг-Ферму", "web_app": {"url": WEBAPP_URL}}]],
                                "resize_keyboard": True
                            }
                        })
                    pg_call("sendMessage", {"chat_id": chat_id, "text": render_farm(p), "reply_markup": main_keyboard()})
                elif low in ("собрать", "добыть"):
                    txt, kb, toast = handle_action(p, "m_collect")
                    pg_call("sendMessage", {"chat_id": chat_id, "text": f"{toast}\n\n{txt}", "reply_markup": kb})
                elif low in ("магазин", "процессоры"):
                    txt, kb = render_shop(p)
                    pg_call("sendMessage", {"chat_id": chat_id, "text": txt, "reply_markup": kb})
                elif low in ("улучшения", "разгон"):
                    txt, kb = render_upgrades(p)
                    pg_call("sendMessage", {"chat_id": chat_id, "text": txt, "reply_markup": kb})
                elif low in ("биржа", "курс"):
                    txt, kb = render_exchange(p)
                    pg_call("sendMessage", {"chat_id": chat_id, "text": txt, "reply_markup": kb})
                elif low in ("бонус", "кейс"):
                    txt, kb, toast = handle_action(p, "m_bonus")
                    pg_call("sendMessage", {"chat_id": chat_id, "text": f"{toast}\n\n{txt}", "reply_markup": kb})
                elif low in ("топ", "топ майнеров"):
                    txt, kb, _ = handle_action(p, "m_top")
                    pg_call("sendMessage", {"chat_id": chat_id, "text": txt, "reply_markup": kb})
            time.sleep(0.03)
        except Exception:
            time.sleep(1)

if __name__ == "__main__":
    run()
