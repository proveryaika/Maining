import json, os, time, ssl, http.client, threading

SUPABASE_HOST = "xmmjbsguejbriymdosxi.supabase.co"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_FILE = os.path.join(BASE_DIR, "mining_cache.json")
LOCAL_SECRET = os.path.join(BASE_DIR, "mining_secret.json")
BARSIK_SECRET = os.path.expanduser("~/barsik/iris_secret.json")

SSL_CTX = ssl._create_unverified_context()
_LOCK = threading.Lock()
_DB = None

def get_sb_key():
    for path in (LOCAL_SECRET, BARSIK_SECRET):
        try:
            with open(path, "r", encoding="utf-8") as f:
                k = json.load(f).get("supabase_key", "").strip()
                if k:
                    return k
        except Exception:
            pass
    return ""

def _sb_upsert(row):
    key = get_sb_key()
    if not key:
        return
    try:
        headers = {"apikey": key, "Content-Type": "application/json", "Prefer": "resolution=merge-duplicates"}
        if not key.startswith("sb_secret_"):
            headers["Authorization"] = f"Bearer {key}"
        conn = http.client.HTTPSConnection(SUPABASE_HOST, timeout=8, context=SSL_CTX)
        conn.request("POST", "/rest/v1/mining_players", body=json.dumps(row).encode("utf-8"), headers=headers)
        conn.getresponse().read()
        conn.close()
    except Exception:
        pass

def load_db():
    global _DB
    with _LOCK:
        if isinstance(_DB, dict):
            return _DB
        if os.path.exists(CACHE_FILE):
            try:
                with open(CACHE_FILE, "r", encoding="utf-8") as f:
                    _DB = json.load(f)
                    if isinstance(_DB, dict):
                        return _DB
            except Exception:
                pass
        _DB = {"players": {}}
        return _DB

def save_db(db):
    global _DB
    with _LOCK:
        _DB = db
        try:
            tmp = CACHE_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(db, f, ensure_ascii=False, indent=2)
            os.replace(tmp, CACHE_FILE)
        except Exception:
            pass

def get_player(uid, first_name="Майнер", username=""):
    db = load_db()
    suid = str(uid)
    players = db.setdefault("players", {})
    if suid not in players:
        players[suid] = {
            "user_id": int(uid),
            "username": (username or "").lstrip("@").lower(),
            "first_name": first_name or "Майнер",
            "gram": 0.0,
            "usdt": 0.0,
            "ghs": 10,
            "mined": 0.0,
            "refs_l1": 0,
            "banned": False,
            "upgs": {},
            "done": {},
            "txs": []
        }
        save_db(db)
    p = players[suid]
    if first_name:
        p["first_name"] = first_name
    if username:
        p["username"] = username.lstrip("@").lower()
    return p

def find_player(query):
    q = str(query or "").strip().lstrip("@").lower()
    if not q:
        return None
    db = load_db()
    for p in db.get("players", {}).values():
        if str(p.get("user_id")) == q or (p.get("username") or "").lower() == q:
            return p
    return None

def save_player(p):
    db = load_db()
    db.setdefault("players", {})[str(p["user_id"])] = p
    save_db(db)
    row = {
        "user_id": int(p["user_id"]),
        "username": p.get("username", ""),
        "first_name": p.get("first_name", ""),
        "balance": round(float(p.get("gram", 0)), 4),
        "hashrate": int(p.get("ghs", 10)),
        "player_data": p
    }
    threading.Thread(target=_sb_upsert, args=(row,), daemon=True).start()
