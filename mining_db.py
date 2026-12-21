import json, os, time, ssl, http.client, urllib.parse

SB_HOST = "xmmjbsguejbriymdosxi.supabase.co"
SB_KEY = "sb_publishable_9jtwVOgUeWyU_U8_Dw_FOg_69Xs8Z3K"
SB_PATH = "/rest/v1/maining_players"
SSL_CTX = ssl._create_unverified_context()

def sb_req(method, query="", body=None, prefer="return=representation"):
    headers = {
        "apikey": SB_KEY,
        "Authorization": f"Bearer {SB_KEY}",
        "Content-Type": "application/json",
        "Prefer": prefer
    }
    raw = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    try:
        conn = http.client.HTTPSConnection(SB_HOST, timeout=8, context=SSL_CTX)
        conn.request(method, SB_PATH + query, body=raw, headers=headers)
        resp = conn.getresponse()
        txt = resp.read().decode("utf-8", "ignore").strip()
        conn.close()
        return json.loads(txt) if txt else []
    except Exception:
        return None
DEFAULT_SETTINGS = {"gram_rate": 5.20, "min_claim": 0.015, "maintenance": False, "global_mult": 1.0, "tax_percent": 0.0, "welcome_gram": 0.0, "welcome_usdt": 0.0, "base_ghs": 1}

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
                r["txs"] = r.get("txs") if isinstance(r.get("txs"), list) else []
                players[uid] = r
    return {"players": players, "settings": dict(DEFAULT_SETTINGS)}

def save_db(data):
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
        "banned": bool(p.get("banned", False)),
        "vip": bool(p.get("vip", False)),
        "txs": (p.get("txs") or [])[:25]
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
        "ghs": 1, "mined": 0.0, "level": 1, "refs_l1": 0,
        "banned": False, "vip": False, "txs": []
    }
    save_player(p)
    return p

def find_player(query):
    q = str(query).strip().lstrip("@")
    if not q: return None
    if q.isdigit():
        rows = sb_req("GET", f"?user_id=eq.{q}&select=*")
        if isinstance(rows, list) and rows: return get_player(rows[0]["user_id"])
    rows = sb_req("GET", f"?username=ilike.{urllib.parse.quote(q)}&select=*")
    if isinstance(rows, list) and rows: return get_player(rows[0]["user_id"])
    return None
