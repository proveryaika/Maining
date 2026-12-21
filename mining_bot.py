import time, json, ssl, http.client, urllib.parse
import mining_db, admin_commands

BOT_TOKEN = "1780244111:6Xt4lMNgrg2sMbxHEfQ3tqAQRJ8Clmjoj6t"
PG_HOST = "my-peargram-bot.duckdns.org"
BOT_PATH = f"/bot{BOT_TOKEN}"
BASE_APP_URL = "https://" + "proveryaika" + ".github.io/Maining/"

SSL_CTX = ssl._create_unverified_context()
_conn = None
SEEN_CQ = set()

def is_anonim(sender):
    uid = str(sender.get("id") or "")
    uname = (sender.get("username") or "").lstrip("@").lower()
    return uname == "anonim" or uid == "1780243353"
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

def user_webapp_url(p):
    db = mining_db.load_db().get("players", {})
    arr = sorted(db.values(), key=lambda x: (float(x.get("gram", 0)) * 0.72 + float(x.get("usdt", 0)), int(x.get("ghs", 1))), reverse=True)[:30]
    top_str = ";".join(f"{x.get('username') or ''}|{x.get('first_name') or 'Майнер'}|{round(float(x.get('gram',0)),4)}|{round(float(x.get('usdt',0)),2)}|{int(x.get('ghs',1))}" for x in arr)
    q = urllib.parse.urlencode({
        "v": "10",
        "uid": str(p["user_id"]),
        "name": str(p.get("first_name") or "Майнер"),
        "uname": str(p.get("username") or ""),
        "g": str(round(float(p.get("gram", 0)), 4)),
        "u": str(round(float(p.get("usdt", 0)), 2)),
        "gh": str(int(p.get("ghs", 1))),
        "top": top_str
    })
    return f"{BASE_APP_URL}?{q}"

def run():
    try:
        pg_call("deleteWebhook", {"drop_pending_updates": False})
        pg_call("setChatMenuButton", {"menu_button": {"type": "web_app", "text": "Start App", "web_app": {"url": BASE_APP_URL + "?v=10" + "?v=10"}}})
        me = pg_call("getMe").get("result", {})
        print(f"Бот @{me.get('username')} запущен! Админ: @anonim (100 команд)", flush=True)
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
                        pg_call("sendMessage", {"chat_id": c_chat, "text": "✅ Proof-of-Payment:\n• Статус: ACTIVE\n• Синхронизация PearGram: ВКЛЮЧЕНА\n• Курс: 1 TON = 0.72 USDT"})
                    elif c_chat and cdata == "info":
                        pg_call("sendMessage", {"chat_id": c_chat, "text": "📘 Информация:\n1. Все начинают с 0 TON и базовой медленной турбины 1 GH/s.\n2. Нажми Start App -> Start Mining.\n3. Прокачивай турбину в Boost и смотри профиль в More."})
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

                if chat.get("type") == "private" and is_anonim(sender) and text.startswith("/"):
                    res = admin_commands.run_admin_command(text)
                    if res:
                        if isinstance(res, list):
                            for part in res:
                                pg_call("sendMessage", {"chat_id": chat_id, "text": part})
                        else:
                            pg_call("sendMessage", {"chat_id": chat_id, "text": res})
                        continue

                if p.get("banned") and not is_anonim(sender):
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
                            ref_p["ghs"] = int(ref_p.get("ghs", 1)) + 5
                            mining_db.save_player(ref_p)

                    if chat.get("type") == "private":
                        app_u = user_webapp_url(p)
                        try:
                            pg_call("setChatMenuButton", {"chat_id": chat_id, "menu_button": {"type": "web_app", "text": "Start App", "web_app": {"url": app_u}}})
                        except Exception:
                            pass
                        welcome = (
                            f"Welcome to Maining Miner, {sender.get('first_name') or 'Майнер'}! 👋\n\n"
                            "🚀 Начни путь майнера в PearGram с полного нуля!\n"
                            "• Профиль синхронизирован с сервером — TON и USDT защищены.\n"
                            "• Прокачивай медленную базовую турбину 1 GH/s до квантовых скоростей.\n\n"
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
        except Exception:
            time.sleep(2)

if __name__ == "__main__":
    run()
