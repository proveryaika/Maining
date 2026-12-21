import json, os, time

DB_FILE = os.path.expanduser("~/Maining/db.json")

DEFAULT_SETTINGS = {
    "gram_rate": 0.72,
    "min_claim": 0.005,
    "maintenance": False,
    "global_mult": 1.0,
    "tax_percent": 0.0,
    "welcome_gram": 0.0,
    "welcome_usdt": 0.0,
    "base_ghs": 1
}
def load_db():
    if not os.path.exists(DB_FILE):
        data = {"players": {}, "settings": dict(DEFAULT_SETTINGS)}
        save_db(data)
        return data
    try:
        with open(DB_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        data.setdefault("players", {})
        data.setdefault("settings", dict(DEFAULT_SETTINGS))
        return data
    except Exception:
        return {"players": {}, "settings": dict(DEFAULT_SETTINGS)}

def save_db(data):
    tmp = DB_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, DB_FILE)
def get_player(user_id, first_name="Майнер", username=""):
    db = load_db()
    uid = str(user_id)
    st = db["settings"]
    if uid not in db["players"]:
        db["players"][uid] = {
            "user_id": uid,
            "first_name": first_name or "Майнер",
            "username": (username or "").lstrip("@"),
            "gram": float(st.get("welcome_gram", 0.0)),
            "usdt": float(st.get("welcome_usdt", 0.0)),
            "ghs": int(st.get("base_ghs", 1)),
            "mined": 0.0, "level": 1, "refs_l1": 0, "referred_by": "",
            "banned": False, "frozen": False, "vip": False,
            "badge": "Новичок", "title": "Start Miner",
            "mult": 1.0, "luck": 1, "energy": 100,
            "txs": [], "upgs": {}, "done": {}
        }
        save_db(db)
    else:
        p = db["players"][uid]
        if first_name:
            p["first_name"] = first_name
        if username:
            p["username"] = username.lstrip("@")
        save_db(db)
    return db["players"][uid]

def save_player(player):
    db = load_db()
    db["players"][str(player["user_id"])] = player
    save_db(db)

def find_player(query):
    db = load_db()
    q = str(query).strip().lstrip("@").lower()
    if q in db["players"]:
        return db["players"][q]
    for p in db["players"].values():
        if (p.get("username") or "").lower() == q:
            return p
    return None
