import time, json, ssl, http.client, urllib.parse
import mining_db

BOT_TOKEN = "1780244111:6Xt4lMNgrg2sMbxHEfQ3tqAQRJ8Clmjoj6t"
PG_HOST = "".join(["my-peargram-bot", ".duckdns.org"])
BOT_PATH = f"/bot{BOT_TOKEN}"
BASE_APP_URL = "https://proveryaika.github.io/Maining/"

SSL_CTX = ssl._create_unverified_context()
_conn = None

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

def build_user_app_url(sender):
    return BASE_APP_URL
    uid = str(sender.get("id") or "")
    fname = str(sender.get("first_name") or "Майнер")
    uname = str(sender.get("username") or "").lstrip("@")
    q = urllib.parse.urlencode({"uid": uid, "name": fname, "uname": uname})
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
                app_url = build_user_app_url(sender)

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
                        try:
                            pg_call("setChatMenuButton", {
                                "chat_id": chat_id,
                                "menu_button": {"type": "web_app", "text": "Start App", "web_app": {"url": app_url}}
                            })
                        except Exception:
                            pass
                        welcome = (
                            f"Добро пожаловать в Maining Miner, {sender.get('first_name') or 'Майнер'}! 👋\n\n"
                            "🚀 Открой облачный майнинг GRAM и USDT прямо в PearGram!\n\n"
                            "• Добывай GRAM в реальном времени и выводи на баланс кошелька\n"
                            "• Улучшай мощность турбины от 0.5 GRAM\n"
                            "• Выполняй миссии и приглашай друзей за бонусы в USDT и GH/s\n\n"
                            "Нажми Start App ниже 👇"
                        )
                        pg_call("sendMessage", {
                            "chat_id": chat_id,
                            "text": welcome,
                            "reply_markup": {
                                "inline_keyboard": [
                                    [{"text": "🔥 Start App", "web_app": {"url": app_url}}],
                                    [{"text": "ℹ️ Информация", "callback_data": "info"}]
                                ]
                            }
                        })
                        pg_call("sendMessage", {
                            "chat_id": chat_id,
                            "text": "Панель быстрого запуска активирована ⚡",
                            "reply_markup": {
                                "keyboard": [[{"text": "🚀 Start App", "web_app": {"url": app_url}}]],
                                "resize_keyboard": True
                            }
                        })
            time.sleep(0.03)
        except Exception:
            time.sleep(1)

if __name__ == "__main__":
    run()
