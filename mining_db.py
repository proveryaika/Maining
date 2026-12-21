import json, os, time, ssl, http.client, urllib.parse

SB_HOST = "xmmjbsguejbriymdosxi.supabase.co"
SB_KEY = "sb_publishable_9jtwVOgUeWyU_U8_Dw_FOg_69Xs8Z3K"
SB_PATH = "/rest/v1/maining_players"
DB_FILE = os.path.expanduser("~/Maining/db.json")
SSL_CTX = ssl._create_unverified_context()

DEFAULT_SETTINGS = {
    "gram_rate": 0.72, "min_claim": 0.015, "maintenance": False,
    "global_mult": 1.0, "tax_percent": 0.0, "welcome_gram": 0.0,
    "welcome_usdt": 0.0, "base_ghs": 1
}

def sb_req(method, query="", body=None, prefer="return=representation"):
    headers = {
        "apikey": SB_KEY,
        "Authorization": f"Bearer {SB_KEY}",
        "Content-Type": "application/json",
        "Prefer": prefer
    }
    raw_body = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    try:
        conn = http.client.HTTPSConnection(SB_HOST, timeout=8, context=SSL_CTX)
        conn.request(method, SB_PATH + query, body=raw_body, headers=headers)
        resp = conn.getresponse()
        txt = resp.read().decode("utf-8", "ignore").strip()
        conn.close()
        return json.loads(txt) if txt else []
    except Exception:
        return None
def load_db():
    rows = sb_req("GET", "?select=*&limit=1000")
    players = {}
    if isinstance(rows, list):
        for r in rows:
            uid = str(r.get("user_id") or "")
            if uid:
                r["gram"] = float(r.get("gram") or 0)
                r["usdt"] = float(r.get("usdt") or 0)
                r["ghs"] = int(r.get("ghs") or 1)
                r["mined"] = float(r.get("mined") or 0)
                r["txs"] = r.get("txs") if isinstance(r.get("txs"), list) else []
                players[uid] = r
        save_db({"players": players, "settings": dict(DEFAULT_SETTINGS)}, push_sb=False)
        return {"players": players, "settings": dict(DEFAULT_SETTINGS)}
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"players": {}, "settings": dict(DEFAULT_SETTINGS)}

def save_db(data, push_sb=True):
    tmp = DB_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, DB_FILE)
    if push_sb:
        for p in data.get("players", {}).values():
            save_player(p)

def save_player(p):
    row = {
        "user_id": str(p["user_id"]),
        "first_name": str(p.get("first_name") or "Майнер"),
        "username": str(p.get("username") or "").lstrip("@"),
        "gram": round(float(p.get("gram") or 0), 6),
        "usdt": round(float(p.get("usdt") or 0), 2),
        "ghs": max(1, int(p.get("ghs") or 1)),
        "mined": round(float(p.get("mined") or 0), 9),
        "level": int(p.get("level") or 1),
        "refs_l1": int(p.get("refs_l1") or 0),
        "referred_by": str(p.get("referred_by") or ""),
        "banned": bool(p.get("banned", False)),
        "frozen": bool(p.get("frozen", False)),
        "vip": bool(p.get("vip", False)),
        "badge": str(p.get("badge") or "Новичок"),
        "title": str(p.get("title") or "Start Miner"),
        "mult": float(p.get("mult") or 1.0),
        "luck": int(p.get("luck") or 1),
        "energy": int(p.get("energy") or 100),
        "txs": (p.get("txs") or [])[:30],
        "upgs": p.get("upgs") or {},
        "done": p.get("done") or {}
    }
    sb_req("POST", "?on_conflict=user_id", [row], prefer="resolution=merge-duplicates,return=minimal")

def get_player(user_id, first_name="Майнер", username=""):
    uid = str(user_id)
    rows = sb_req("GET", f"?user_id=eq.{urllib.parse.quote(uid)}&select=*")
    if isinstance(rows, list) and rows:
        p = rows[0]
        p["gram"] = float(p.get("gram") or 0)
        p["usdt"] = float(p.get("usdt") or 0)
        p["ghs"] = int(p.get("ghs") or 1)
        p["mined"] = float(p.get("mined") or 0)
        p["txs"] = p.get("txs") if isinstance(p.get("txs"), list) else []
        changed = False
        if first_name and p.get("first_name") != first_name:
            p["first_name"] = first_name; changed = True
        cu = (username or "").lstrip("@")
        if cu and p.get("username") != cu:
            p["username"] = cu; changed = True
        if changed:
            save_player(p)
        return p
    p = {
        "user_id": uid, "first_name": first_name or "Майнер",
        "username": (username or "").lstrip("@"), "gram": 0.0, "usdt": 0.0,
        "ghs": 1, "mined": 0.0, "level": 1, "refs_l1": 0, "referred_by": "",
        "banned": False, "frozen": False, "vip": False, "badge": "Новичок",
        "title": "Start Miner", "mult": 1.0, "luck": 1, "energy": 100,
        "txs": [], "upgs": {}, "done": {}
    }
    save_player(p)
    return p

def find_player(query):
    q = str(query).strip().lstrip("@")
    if not q:
        return None
    if q.isdigit():
        rows = sb_req("GET", f"?user_id=eq.{q}&select=*")
        if isinstance(rows, list) and rows:
            return get_player(rows[0]["user_id"])
    rows = sb_req("GET", f"?username=ilike.{urllib.parse.quote(q)}&select=*")
    if isinstance(rows, list) and rows:
        return get_player(rows[0]["user_id"])
    return None
