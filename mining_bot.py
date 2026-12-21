import time, json, ssl, http.client, urllib.parse
import mining_db

BOT_TOKEN = "1780244111:6Xt4lMNgrg2sMbxHEfQ3tqAQRJ8Clmjoj6t"
PG_HOST = "".join(["my-peargram-bot", ".duckdns.org"])
BOT_PATH = f"/bot{BOT_TOKEN}"
BASE_APP_URL = "https://" + "proveryaika" + ".github.io/Maining/"

SSL_CTX = ssl._create_unverified_context()
_conn = None
SEEN_CQ = set()

ADMIN_HELP = (
    "👑 Личная панель управления @anonim (Maining Miner):\n\n"
    "• /команды — показать этот список команд\n"
    "• /ton @user [кол-во] — выдать GRAM на баланс игрока\n"
    "• /usdt @user [кол-во] — выдать USDT на баланс игрока\n"
    "• /gh @user [кол-во] — добавить мощность GH/s игроку\n"
    "• /setton @user [кол-во] — установить точный баланс GRAM\n"
    "• /setusdt @user [кол-во] — установить точный баланс USDT\n"
    "• /setgh @user [кол-во] — установить точную мощность GH/s\n"
    "• /giveall [gram] [usdt] — выдать бонус всем игрокам\n"
    "• /info @user — профиль, балансы и GH/s игрока\n"
    "• /top — топ-15 игроков по GRAM и мощности\n"
    "• /stats — общая статистика всех майнеров\n"
    "• /ban @user — заблокировать игрока в боте\n"
    "• /unban @user — разблокировать игрока\n"
    "• /reset @user — обнулить прогресс игрока"
)

def is_admin(sender):
    uid = str(sender.get("id") or "")
    uname = (sender.get("username") or "").lstrip("@").lower()
    return uid == "1780243353" or uname == "anonim"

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

def handle_admin_cmd(text):
    parts = text.split()
    cmd = parts[0].lower()
    if cmd in ("/команды", "команды", "/commands", "/admin"):
        return ADMIN_HELP
    if cmd == "/stats":
        players = list(mining_db.load_db().get("players", {}).values())
        tot_g = round(sum(float(x.get("gram", 0)) for x in players), 4)
        tot_u = round(sum(float(x.get("usdt", 0)) for x in players), 2)
        tot_gh = sum(int(x.get("ghs", 10)) for x in players)
        return f"📊 Статистика Maining Miner:\n• Всего игроков: {len(players)}\n• Суммарно GRAM: {tot_g}\n• Суммарно USDT: {tot_u}\n• Общий хешрейт: {tot_gh} GH/s"
    if cmd == "/top":
        players = sorted(mining_db.load_db().get("players", {}).values(), key=lambda x: float(x.get("gram", 0)), reverse=True)[:15]
        if not players:
            return "Список игроков пока пуст."
        lines = ["🏆 Топ-15 майнеров:\n"]
        for i, pl in enumerate(players, 1):
            tag = f"@{pl['username']}" if pl.get("username") else f"{pl.get('first_name')} ({pl.get('user_id')})"
            lines.append(f"{i}. {tag} — {round(float(pl.get('gram', 0)), 4)} GRAM | {round(float(pl.get('usdt', 0)), 2)} USDT | {pl.get('ghs', 10)} GH/s")
        return "\n".join(lines)
    if cmd == "/giveall":
        if len(parts) < 2:
            return "Формат: /giveall [gram] [usdt]"
        add_g = float(parts[1].replace(",", "."))
        add_u = float(parts[2].replace(",", ".")) if len(parts) >= 3 else 0.0
        players = list(mining_db.load_db().get("players", {}).values())
        for pl in players:
            pl["gram"] = round(float(pl.get("gram", 0)) + add_g, 4)
            pl["usdt"] = round(float(pl.get("usdt", 0)) + add_u, 2)
            mining_db.save_player(pl)
        return f"✅ Выдано всем ({len(players)} чел.): +{add_g} GRAM и +{add_u} USDT!"
    if len(parts) < 2:
        return None
    target = mining_db.find_player(parts[1])
    if not target:
        return f"❌ Игрок {parts[1]} не найден в базе (пусть сначала нажмёт /start в боте)."
    t_tag = f"@{target['username']}" if target.get("username") else str(target["user_id"])
    if cmd == "/info":
        return (
            f"🪪 Карточка майнера {t_tag} (ID: {target['user_id']}):\n"
            f"• GRAM: {round(float(target.get('gram', 0)), 4)}\n"
            f"• USDT: {round(float(target.get('usdt', 0)), 2)}\n"
            f"• Мощность: {target.get('ghs', 10)} GH/s\n"
            f"• Рефералов: {target.get('refs_l1', 0)}\n"
            f"• Статус: {'🚫 Забанен' if target.get('banned') else '✅ Активен'}"
        )
    if cmd == "/ban":
        target["banned"] = True
        mining_db.save_player(target)
        return f"🚫 Игрок {t_tag} заблокирован."
    if cmd == "/unban":
        target["banned"] = False
        mining_db.save_player(target)
        return f"✅ Игрок {t_tag} разблокирован."
    if cmd == "/reset":
        target["gram"] = 0.0; target["usdt"] = 0.0; target["ghs"] = 10; target["mined"] = 0.0; target["upgs"] = {}; target["done"] = {}; target["txs"] = []
        mining_db.save_player(target)
        return f"♻️ Прогресс игрока {t_tag} полностью обнулён."
    if len(parts) < 3:
        return f"Укажи количество: {cmd} @username 10"
    val = float(parts[2].replace(",", "."))
    if cmd == "/ton":
        target["gram"] = round(float(target.get("gram", 0)) + val, 4)
        target.setdefault("txs", []).insert(0, {"date": time.strftime("%H:%M:%S %d.%m.%Y"), "sum": f"+{val} GRAM", "type": "Админ-выдача"})
        mining_db.save_player(target)
        return f"✅ Выдано +{val} GRAM игроку {t_tag} (Теперь: {target['gram']} GRAM)."
    if cmd == "/usdt":
        target["usdt"] = round(float(target.get("usdt", 0)) + val, 2)
        target.setdefault("txs", []).insert(0, {"date": time.strftime("%H:%M:%S %d.%m.%Y"), "sum": f"+{val} USDT", "type": "Админ-выдача"})
        mining_db.save_player(target)
        return f"✅ Выдано +{val} USDT игроку {t_tag} (Теперь: {target['usdt']} USDT)."
    if cmd == "/gh":
        target["ghs"] = max(1, int(target.get("ghs", 10)) + int(val))
        mining_db.save_player(target)
        return f"⚡ Мощность {t_tag} изменена на +{int(val)} GH/s (Теперь: {target['ghs']} GH/s)."
    if cmd == "/setton":
        target["gram"] = round(max(0.0, val), 4)
        mining_db.save_player(target)
        return f"✅ Баланс GRAM игрока {t_tag} установлен на {target['gram']} GRAM."
    if cmd == "/setusdt":
        target["usdt"] = round(max(0.0, val), 2)
        mining_db.save_player(target)
        return f"✅ Баланс USDT игрока {t_tag} установлен на {target['usdt']} USDT."
    if cmd == "/setgh":
        target["ghs"] = max(1, int(val))
        mining_db.save_player(target)
        return f"⚡ Мощность игрока {t_tag} установлена на {target['ghs']} GH/s."
    return None
def user_webapp_url(p):
    q = urllib.parse.urlencode({
        "uid": str(p["user_id"]),
        "name": str(p.get("first_name") or "Майнер"),
        "uname": str(p.get("username") or ""),
        "g": str(round(float(p.get("gram", 0)), 4)),
        "u": str(round(float(p.get("usdt", 0)), 2)),
        "gh": str(int(p.get("ghs", 10)))
    })
    return f"{BASE_APP_URL}?{q}"

def run():
    try:
        pg_call("deleteWebhook", {"drop_pending_updates": False})
        pg_call("setChatMenuButton", {"menu_button": {"type": "web_app", "text": "Start App", "web_app": {"url": BASE_APP_URL}}})
    except Exception:
        pass
    try:
        me = pg_call("getMe").get("result", {})
        print(f"Майнинг-бот @{me.get('username')} (ID: {me.get('id')}) запущен!", flush=True)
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
                    if len(SEEN_CQ) > 300:
                        SEEN_CQ.clear()
                    c_chat = ((cq.get("message") or {}).get("chat") or {}).get("id")
                    cdata = str(cq.get("data") or "")
                    try:
                        pg_call("answerCallbackQuery", {"callback_query_id": cq_id})
                    except Exception:
                        pass
                    if c_chat and cdata == "proof":
                        pg_call("sendMessage", {"chat_id": c_chat, "text": "✅ Proof-of-Payment:\n\n• Статус облачного майнинга: ACTIVE\n• Курс: 1 GRAM = 0.72 USDT\n• Минимальный сбор: 0.015 GRAM"})
                    elif c_chat and cdata == "info":
                        pg_call("sendMessage", {"chat_id": c_chat, "text": "📘 Информация:\n\n1. Нажми Start App для запуска майнинг-турбины.\n2. Прокачивай мощность от 0.5 GRAM и 0.7 GRAM.\n3. Выполняй задания и приглашай друзей за награды в USDT."})
                    continue

                msg = item.get("message") or {}
                chat = msg.get("chat") or {}
                chat_id = chat.get("id")
                sender = msg.get("from") or {}
                if not chat_id or sender.get("is_bot"):
                    continue
                text = str(msg.get("text") or "").strip()
                if not text:
                    continue

                p = mining_db.get_player(sender["id"], sender.get("first_name") or "Майнер", sender.get("username") or "")

                if chat.get("type") == "private" and is_admin(sender):
                    adm_res = handle_admin_cmd(text)
                    if adm_res:
                        pg_call("sendMessage", {"chat_id": chat_id, "text": adm_res})
                        continue

                if p.get("banned") and not is_admin(sender):
                    continue

                if text.lower().startswith("/start"):
                    parts = text.split(None, 1)
                    if len(parts) > 1 and parts[1].startswith("ref_"):
                        ref_id = parts[1][4:].strip()
                        if ref_id.isdigit() and ref_id != str(sender["id"]) and not p.get("referred_by"):
                            p["referred_by"] = ref_id
                            mining_db.save_player(p)
                            ref_p = mining_db.get_player(int(ref_id))
                            ref_p["refs_l1"] = int(ref_p.get("refs_l1", 0)) + 1
                            ref_p["usdt"] = round(float(ref_p.get("usdt", 0)) + 0.5, 2)
                            ref_p["ghs"] = int(ref_p.get("ghs", 10)) + 15
                            mining_db.save_player(ref_p)

                    if chat.get("type") == "private":
                        app_u = user_webapp_url(p)
                        try:
                            pg_call("setChatMenuButton", {"chat_id": chat_id, "menu_button": {"type": "web_app", "text": "Start App", "web_app": {"url": app_u}}})
                        except Exception:
                            pass
                        welcome = (
                            f"Welcome to Maining Miner, {sender.get('first_name') or 'Майнер'}! 👋\n\n"
                            "🚀 Открой революционное Mine-To-Earn приложение в PearGram!\n\n"
                            "Добывай GRAM в реальном времени, покупай улучшения от 0.5 GRAM, выполняй миссии и приглашай друзей.\n\n"
                            "Tap Start App 👇"
                        )
                        pg_call("sendMessage", {
                            "chat_id": chat_id,
                            "text": welcome,
                            "reply_markup": {
                                "inline_keyboard": [
                                    [{"text": "🔥 Start App", "web_app": {"url": app_u}}],
                                    [{"text": "✅ Proof-of-Payment ✅", "callback_data": "proof"}],
                                    [{"text": "📘 Information 📘", "callback_data": "info"}]
                                ]
                            }
                        })
                        pg_call("sendMessage", {
                            "chat_id": chat_id,
                            "text": "Панель запуска готова ⚡",
                            "reply_markup": {
                                "keyboard": [[{"text": "🚀 Start App", "web_app": {"url": app_u}}]],
                                "resize_keyboard": True
                            }
                        })
            time.sleep(0.03)
        except Exception:
            time.sleep(1)

if __name__ == "__main__":
    run()
                            "text": "👇 Используй меню ниже для быстрого запуска:",
                            "reply_markup": {
                                "keyboard": [[{"text": "⚡ Открыть Maining Miner", "web_app": {"url": app_u}}]],
                                "resize_keyboard": True
                            }
                        })
        except Exception:
            time.sleep(2)

if __name__ == "__main__":
    run()
