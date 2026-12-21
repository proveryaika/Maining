import json, os, time, ssl, http.client, threading, math, random

SUPABASE_HOST = "xmmjbsguejbriymdosxi.supabase.co"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_FILE = os.path.join(BASE_DIR, "mining_cache.json")
LOCAL_SECRET = os.path.join(BASE_DIR, "mining_secret.json")
BARSIK_SECRET = os.path.expanduser("~/barsik/iris_secret.json")

SSL_CTX = ssl._create_unverified_context()
_LOCK = threading.Lock()
_DB = None

RIGS = [
    {"id": 1, "name": "Intel Celeron G5900", "hash": 15, "price": 120, "emoji": "🖥"},
    {"id": 2, "name": "AMD Ryzen 5 5600X", "hash": 55, "price": 450, "emoji": "⚙️"},
    {"id": 3, "name": "Intel Core i9-14900K", "hash": 160, "price": 1400, "emoji": "🔥"},
    {"id": 4, "name": "NVIDIA RTX 3080 Ti", "hash": 480, "price": 4200, "emoji": "🎮"},
    {"id": 5, "name": "NVIDIA RTX 4090 OC", "hash": 1350, "price": 11500, "emoji": "💎"},
    {"id": 6, "name": "ASIC Antminer S21 Pro", "hash": 4200, "price": 34000, "emoji": "🏭"},
    {"id": 7, "name": "Квантовый Крипто-Кластер", "hash": 15000, "price": 110000, "emoji": "🚀"}
]

UPGRADES = [
    {"key": "cool", "name": "Водяное охлаждение", "base_price": 250, "mult": 1.65, "bonus_txt": "+15% к скорости добычи", "emoji": "❄️"},
    {"key": "psu", "name": "Блок питания Platinum", "base_price": 400, "mult": 1.75, "bonus_txt": "+20% к эффективности", "emoji": "⚡"},
    {"key": "oc", "name": "Разгон ядра и памяти", "base_price": 700, "mult": 1.85, "bonus_txt": "+25% к хешрейту", "emoji": "🚀"},
    {"key": "ai", "name": "ИИ-трейдер на бирже", "base_price": 1500, "mult": 2.0, "bonus_txt": "+10% к курсу продажи", "emoji": "🤖"}
]

COINS = {
    "BTC": {"name": "Bitcoin", "base": 65000.0, "rate": 0.000018, "emoji": "₿"},
    "ETH": {"name": "Ethereum", "base": 3400.0, "rate": 0.00035, "emoji": "Ξ"},
    "TON": {"name": "Toncoin", "base": 6.8, "rate": 0.18, "emoji": "💎"},
    "DOGE": {"name": "Dogecoin", "base": 0.32, "rate": 3.8, "emoji": "🐕"}
}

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

def get_prices():
    t = time.time() / 300.0
    out = {}
    for sym, info in COINS.items():
        wave = 1.0 + 0.18 * math.sin(t + len(sym) * 1.7) + 0.07 * math.cos(t * 2.3)
        out[sym] = round(info["base"] * wave, 4 if info["base"] < 10 else 2)
    return out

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
        resp = conn.getresponse()
        resp.read()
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

def calc_hashrate(p):
    base_h = 10
    rigs_owned = p.get("rigs", {})
    for r in RIGS:
        cnt = int(rigs_owned.get(str(r["id"]), 0))
        base_h += cnt * r["hash"]
    upg = p.get("upgrades", {})
    mult = 1.0 + int(upg.get("cool", 0)) * 0.15 + int(upg.get("psu", 0)) * 0.20 + int(upg.get("oc", 0)) * 0.25
    return int(round(base_h * mult))

def get_player(uid, first_name="Майнер", username=""):
    db = load_db()
    suid = str(uid)
    players = db.setdefault("players", {})
    now = time.time()
    if suid not in players:
        players[suid] = {
            "user_id": int(uid),
            "username": (username or "").lstrip("@").lower(),
            "first_name": first_name or "Майнер",
            "balance": 150.0,
            "active_coin": "TON",
            "wallet": {"BTC": 0.0, "ETH": 0.0, "TON": 0.0, "DOGE": 0.0},
            "rigs": {"1": 1},
            "upgrades": {"cool": 0, "psu": 0, "oc": 0, "ai": 0},
            "last_collect": now,
            "last_bonus": 0.0,
            "total_earned": 150.0
        }
        save_db(db)
    p = players[suid]
    if first_name:
        p["first_name"] = first_name
    if username:
        p["username"] = username.lstrip("@").lower()
    p["hashrate"] = calc_hashrate(p)
    return p

def pending_crypto(p):
    elapsed_hrs = min(24.0, max(0.0, (time.time() - float(p.get("last_collect", time.time()))) / 3600.0))
    coin = p.get("active_coin", "TON")
    if coin not in COINS:
        coin = "TON"
    hr = calc_hashrate(p)
    amount = (hr / 10.0) * COINS[coin]["rate"] * elapsed_hrs
    return coin, round(amount, 6), int(elapsed_hrs * 60)

def save_player(p):
    p["hashrate"] = calc_hashrate(p)
    db = load_db()
    db.setdefault("players", {})[str(p["user_id"])] = p
    save_db(db)
    row = {
        "user_id": int(p["user_id"]),
        "username": p.get("username", ""),
        "first_name": p.get("first_name", ""),
        "balance": round(float(p.get("balance", 0)), 2),
        "hashrate": int(p.get("hashrate", 10)),
        "player_data": p
    }
    threading.Thread(target=_sb_upsert, args=(row,), daemon=True).start()
