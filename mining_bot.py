import urllib.parse
import time, json, ssl, http.client
import mining_db, admin_commands

BOT_TOKEN = "1780244111:6Xt4lMNgrg2sMbxHEfQ3tqAQRJ8Clmjoj6t"
PG_HOST = "my-peargram-bot.duckdns.org"
BOT_PATH = f"/bot{BOT_TOKEN}"
APP_URL = "https://" + "proveryaika" + ".github.io/Maining/?v=35"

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
            return json.loads(raw) if raw else {"ok": False, "result": []}
        except Exception:
            try:
                if _conn: _conn.close()
            except Exception:
                pass
            _conn = None
            if attempt == 1:
                return {"ok": False, "result": []}
def run():
    try:
        pg_call("deleteWebhook", {"drop_pending_updates": False})
        pg_call("setChatMenuButton", {"menu_button": {"type": "web_app", "text": "Start App", "web_app": {"url": f"{APP_URL}&" + urllib.parse.urlencode({"uid": str(sender["id"]), "name": sender.get("first_name") or "Майнер", "uname": sender.get("username") or ""})}}})
        me = pg_call("getMe").get("result", {})
        print(f"Бот @{me.get('username')} запущен! Админ @anonim активен.", flush=True)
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
                    if cq_id in SEEN_CQ: continue
                    SEEN_CQ.add(cq_id)
                    c_chat = ((cq.get("message") or {}).get("chat") or {}).get("id")
                    cdata = str(cq.get("data") or "")
                    pg_call("answerCallbackQuery", {"callback_query_id": cq_id})
                    if c_chat and cdata == "proof":
                        pg_call("sendMessage", {"chat_id": c_chat, "text": "✅ Proof-of-Payment:\n• База данных: Supabase SQL\n• Курс обмена: 1 TON = 5.20 USDT"})
                    elif c_chat and cdata == "info":
                        pg_call("sendMessage", {"chat_id": c_chat, "text": "📘 Информация:\n1. Все начинают с 0 TON и базовой турбины 1 GH/s.\n2. Профиль и балансы сохраняются в облаке."})
                    continue

                msg = item.get("message") or {}
                chat = msg.get("chat") or {}
                chat_id = chat.get("id")
                sender = msg.get("from") or {}
                if not chat_id or sender.get("is_bot"): continue
                text = str(msg.get("text") or "").strip()
                if not text: continue

                p = mining_db.get_player(sender["id"], sender.get("first_name") or "Майнер", sender.get("username") or "")

                if chat.get("type") == "private" and text.startswith("/") and not text.lower().startswith("/start"):
                    res = admin_commands.run_admin_command(text)
                    if res:
                        if isinstance(res, list):
                            for part in res: pg_call("sendMessage", {"chat_id": chat_id, "text": part})
                        else:
                            pg_call("sendMessage", {"chat_id": chat_id, "text": res})
                        continue

                if p.get("banned") and not is_anonim(sender): continue

                if text.lower().startswith("/start") and chat.get("type") == "private":
                    pg_call("setChatMenuButton", {"chat_id": chat_id, "menu_button": {"type": "web_app", "text": "Start App", "web_app": {"url": f"{APP_URL}&" + urllib.parse.urlencode({"uid": str(sender["id"]), "name": sender.get("first_name") or "Майнер", "uname": sender.get("username") or ""})}}})
                    pg_call("sendMessage", {
                        "chat_id": chat_id,
                        "text": f"Welcome to Maining Miner, {sender.get('first_name') or 'Майнер'}! 👋\n\n💎 Баланс: {round(p['gram'], 4)} TON | {round(p['usdt'], 2)} USDT | ⚡ {p['ghs']} GH/s\n\nTap Start App 👇",
                        "reply_markup": {"inline_keyboard": [[{"text": "🔥 Start App", "web_app": {"url": f"{APP_URL}&" + urllib.parse.urlencode({"uid": str(sender["id"]), "name": sender.get("first_name") or "Майнер", "uname": sender.get("username") or ""})}}], [{"text": "✅ Proof-of-Payment ✅", "callback_data": "proof"}], [{"text": "📘 Information 📘", "callback_data": "info"}]]}
                    })
        except Exception:
            time.sleep(2)

if __name__ == "__main__":
    run()
