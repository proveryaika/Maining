import time, json, ssl, threading, http.client, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import mining_db, admin_commands

BOT_TOKEN = "1780244111:6Xt4lMNgrg2sMbxHEfQ3tqAQRJ8Clmjoj6t"
PG_HOST = "my-peargram-bot.duckdns.org"
BOT_PATH = f"/bot{BOT_TOKEN}"
BASE_APP_URL = "https://" + "proveryaika" + ".github.io/Maining/"
API_PORT = 8765

SSL_CTX = ssl._create_unverified_context()
_conn = None
SEEN_CQ = set()

def is_anonim(sender):
    uid = str(sender.get("id") or "")
    uname = (sender.get("username") or "").lstrip("@").lower()
    return uname == "anonim" or uid in ("1780243353",)
class SyncHandler(BaseHTTPRequestHandler):
    def _send(self, obj, code=200):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_OPTIONS(self):
        self._send({"ok": True})

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(parsed.query)
        uid = (qs.get("uid") or [""])[0]
        if parsed.path == "/sync" and uid.isdigit():
            p = mining_db.get_player(uid)
            db = mining_db.load_db().get("players", {})
            arr = sorted(db.values(), key=lambda x: (float(x.get("gram", 0))*0.72 + float(x.get("usdt", 0)), int(x.get("ghs", 1))), reverse=True)[:50]
            top = [{"uname": x.get("username") or "", "name": x.get("first_name") or "Майнер", "ton": round(float(x.get("gram", 0)), 4), "usdt": round(float(x.get("usdt", 0)), 2), "ghs": int(x.get("ghs", 1))} for x in arr]
            self._send({"ok": True, "player": p, "top": top})
        else:
            self._send({"ok": False}, 400)

    def do_POST(self):
        ln = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(ln).decode("utf-8") or "{}")
        uid = str(body.get("uid") or "")
        if not uid.isdigit():
            return self._send({"ok": False}, 400)
        p = mining_db.get_player(uid, body.get("name") or "Майнер", body.get("uname") or "")
        if "ton" in body: p["gram"] = round(max(0.0, float(body["ton"])), 6)
        if "usdt" in body: p["usdt"] = round(max(0.0, float(body["usdt"])), 2)
        if "gh" in body: p["ghs"] = max(1, int(body["gh"]))
        if "txs" in body and isinstance(body["txs"], list): p["txs"] = body["txs"][:30]
        mining_db.save_player(p)
        self._send({"ok": True, "player": p})

    def log_message(self, *a):
        pass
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

def user_webapp_url(p):
    db = mining_db.load_db().get("players", {})
    arr = sorted(db.values(), key=lambda x: (float(x.get("gram", 0))*0.72 + float(x.get("usdt", 0)), int(x.get("ghs", 1))), reverse=True)[:30]
    top_str = ";".join(f"{x.get('username') or ''}|{x.get('first_name') or 'Майнер'}|{round(float(x.get('gram',0)),4)}|{round(float(x.get('usdt',0)),2)}|{int(x.get('ghs',1))}" for x in arr)
    q = urllib.parse.urlencode({
        "v": "15", "uid": str(p["user_id"]), "name": str(p.get("first_name") or "Майнер"),
        "uname": str(p.get("username") or ""), "g": str(round(float(p.get("gram", 0)), 4)),
        "u": str(round(float(p.get("usdt", 0)), 2)), "gh": str(int(p.get("ghs", 1))),
        "api": f"http://127.0.0.1:{API_PORT}", "top": top_str
    })
    return f"{BASE_APP_URL}?{q}"

def run():
    threading.Thread(target=lambda: ThreadingHTTPServer(("0.0.0.0", API_PORT), SyncHandler).serve_forever(), daemon=True).start()
    try:
        pg_call("deleteWebhook", {"drop_pending_updates": False})
        pg_call("setChatMenuButton", {"menu_button": {"type": "web_app", "text": "Start App", "web_app": {"url": BASE_APP_URL + "?v=15"}}})
        me = pg_call("getMe").get("result", {})
        print(f"Бот @{me.get('username')} запущен! API: {API_PORT}", flush=True)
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
                        pg_call("sendMessage", {"chat_id": c_chat, "text": "✅ Proof-of-Payment:\n• Статус: ACTIVE\n• Синхронизация PearGram: ВКЛЮЧЕНА\n• Курс: 1 TON = 0.72 USDT"})
                    elif c_chat and cdata == "info":
                        pg_call("sendMessage", {"chat_id": c_chat, "text": "📘 Информация:\n1. Все начинают с 0 TON и базовой турбины 1 GH/s.\n2. Прокачивай мощность во вкладке Boost."})
                    continue

                msg = item.get("message") or {}
                chat = msg.get("chat") or {}
                chat_id = chat.get("id")
                sender = msg.get("from") or {}
                if not chat_id or sender.get("is_bot"): continue

                # Приём данных из Mini App (tg.sendData) для мгновенного сохранения на сервере
                wad = (msg.get("web_app_data") or {}).get("data")
                if wad:
                    try:
                        d = json.loads(wad)
                        p = mining_db.get_player(sender["id"], sender.get("first_name") or "Майнер", sender.get("username") or "")
                        p["gram"] = round(float(d.get("ton", p["gram"])), 6)
                        p["usdt"] = round(float(d.get("usdt", p["usdt"])), 2)
                        p["ghs"] = max(1, int(d.get("gh", p["ghs"])))
                        mining_db.save_player(p)
                        pg_call("sendMessage", {"chat_id": chat_id, "text": f"✅ Прогресс синхронизирован: {p['gram']} TON | {p['usdt']} USDT | {p['ghs']} GH/s"})
                    except Exception:
                        pass
                    continue

                text = str(msg.get("text") or "").strip()
                if not text: continue
                p = mining_db.get_player(sender["id"], sender.get("first_name") or "Майнер", sender.get("username") or "")

                if chat.get("type") == "private" and is_anonim(sender) and text.startswith("/"):
                    res = admin_commands.run_admin_command(text)
                    if res:
                        if isinstance(res, list):
                            for part in res: pg_call("sendMessage", {"chat_id": chat_id, "text": part})
                        else:
                            pg_call("sendMessage", {"chat_id": chat_id, "text": res})
                        continue

                if p.get("banned") and not is_anonim(sender): continue

                if text.lower().startswith("/start"):
                    if chat.get("type") == "private":
                        app_u = user_webapp_url(p)
                        pg_call("setChatMenuButton", {"chat_id": chat_id, "menu_button": {"type": "web_app", "text": "Start App", "web_app": {"url": app_u}}})
                        pg_call("sendMessage", {
                            "chat_id": chat_id,
                            "text": f"Welcome to Maining Miner, {sender.get('first_name') or 'Майнер'}! 👋\n\n💎 Баланс: {round(p['gram'], 4)} TON | {round(p['usdt'], 2)} USDT | ⚡ {p['ghs']} GH/s\n\nTap Start App 👇",
                            "reply_markup": {"inline_keyboard": [[{"text": "🔥 Start App", "web_app": {"url": app_u}}], [{"text": "✅ Proof-of-Payment ✅", "callback_data": "proof"}], [{"text": "📘 Information 📘", "callback_data": "info"}]]}
                        })
        except Exception:
            time.sleep(2)

if __name__ == "__main__":
    run()
