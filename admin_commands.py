import time, json, random, shutil, os
import mining_db

COMMANDS_LIST = [
    "/команды — показать все 100 команд @anonim",
    "/ton @user [кол-во] — выдать TON (GRAM) на баланс",
    "/usdt @user [кол-во] — выдать USDT на баланс",
    "/gh @user [кол-во] — добавить GH/s игроку",
    "/setton @user [кол-во] — точный баланс TON",
    "/setusdt @user [кол-во] — точный баланс USDT",
    "/setgh @user [кол-во] — точный GH/s",
    "/delton @user [кол-во] — списать TON",
    "/delusdt @user [кол-во] — списать USDT",
    "/delgh @user [кол-во] — уменьшить GH/s",
    "/info @user — карточка игрока",
    "/profile @user — профиль и синхронизация",
    "/txs @user — транзакции игрока",
    "/cleartxs @user — очистить транзакции",
    "/ban @user — заблокировать игрока",
    "/unban @user — разблокировать игрока",
    "/freeze @user — заморозить майнинг",
    "/unfreeze @user — разморозить майнинг",
    "/vip @user — выдать VIP (x1.5)",
    "/unvip @user — снять VIP",
    "/setlvl @user [ур] — уровень турбины",
    "/addlvl @user [ур] — добавить уровни",
    "/setbadge @user [текст] — значок профиля",
    "/settitle @user [текст] — титул игрока",
    "/setmult @user [x] — множитель добычи",
    "/setluck @user [1-100] — удача игрока",
    "/setenergy @user [0-100] — энергия турбины",
    "/addref @user [кол-во] — добавить рефералов",
    "/setref @user [кол-во] — число рефералов",
    "/reset @user — обнулить игрока до нуля",
    "/reset_tasks @user — сбросить задания",
    "/reset_upgs @user — сбросить улучшения",
    "/giveall [ton] [usdt] — раздать всем TON и USDT",
    "/giveall_ton [кол-во] — раздать всем TON",
    "/giveall_usdt [кол-во] — раздать всем USDT",
    "/giveall_gh [кол-во] — раздать всем GH/s",
    "/rain [ton] — случайный дроп TON",
    "/rain_usdt [usdt] — случайный дроп USDT",
    "/top — топ-15 по TON",
    "/top_usdt — топ-15 по USDT",
    "/top_gh — топ-15 по GH/s",
    "/top_refs — топ-15 рефоводов",
    "/stats — статистика сервера",
    "/online — список всех ID в базе",
    "/banned_list — список забаненных",
    "/vip_list — список VIP игроков",
    "/rate [курс] — курс 1 TON в USDT",
    "/minclaim [сумма] — мин. сбор TON",
    "/globalmult [x] — множитель сервера",
    "/tax [процент] — комиссия обмена",
    "/welcometon [кол-во] — бонус TON новичкам",
    "/welcomeusdt [кол-во] — бонус USDT новичкам",
    "/basegh [кол-во] — стартовый GH/s",
    "/maint_on — включить техработы",
    "/maint_off — выключить техработы",
    "/backup — копия базы db.json",
    "/dbsize — размер базы данных",
    "/double_ton @user — удвоить TON",
    "/double_usdt @user — удвоить USDT",
    "/double_gh @user — удвоить GH/s",
    "/half_ton @user — урезать TON вдвое",
    "/half_gh @user — урезать GH/s вдвое",
    "/zero_ton @user — обнулить TON",
    "/zero_usdt @user — обнулить USDT",
    "/zero_gh @user — сбросить GH/s на 1",
    "/gift_starter @user — набор Starter",
    "/gift_pro @user — набор Pro",
    "/gift_whale @user — набор Whale",
    "/boost10 @user — +10 GH/s",
    "/boost50 @user — +50 GH/s",
    "/boost100 @user — +100 GH/s",
    "/boost500 @user — +500 GH/s",
    "/boost1000 @user — +1000 GH/s",
    "/pay1 @user — +1 TON",
    "/pay5 @user — +5 TON",
    "/pay10 @user — +10 TON",
    "/pay50 @user — +50 TON",
    "/pay100 @user — +100 TON",
    "/usd1 @user — +1 USDT",
    "/usd5 @user — +5 USDT",
    "/usd10 @user — +10 USDT",
    "/usd50 @user — +50 USDT",
    "/usd100 @user — +100 USDT",
    "/verify @user — выдать верификацию",
    "/unverify @user — снять верификацию",
    "/legend @user — статус Легенда",
    "/anonim_max — макс. прокачка @anonim",
    "/econ — настройки экономики",
    "/reset_econ — сброс экономики",
    "/clean_zeros — удалить пустые аккаунты",
    "/total_ton — сумма TON на сервере",
    "/total_usdt — сумма USDT на сервере",
    "/total_gh — общий хешрейт сервера",
    "/count — число игроков в базе",
    "/last — последние 5 игроков",
    "/find_id [id] — поиск по ID",
    "/add_mined @user [ton] — в счётчик добычи",
    "/claim_for @user — собрать майнинг игрока",
    "/ping — проверка сервера",
    "/version — версия ядра"
]
def run_admin_command(text):
    parts = text.strip().split()
    if not parts:
        return None
    cmd = parts[0].lower()

    if cmd in ("/команды", "команды", "/commands", "/help_admin"):
        mid = len(COMMANDS_LIST) // 2
        p1 = "👑 Панель @anonim (1/2 — 50 команд):\n\n" + "\n".join(COMMANDS_LIST[:mid])
        p2 = "👑 Панель @anonim (2/2 — 50 команд):\n\n" + "\n".join(COMMANDS_LIST[mid:])
        return [p1, p2]

    db = mining_db.load_db()
    players = db["players"]
    st = db["settings"]

    if cmd == "/ping":
        return "🏓 Pong! Сервер и база db.json работают."
    if cmd == "/version":
        return "⚙️ Maining Miner Core v2.0 (PearGram Sync)"
    if cmd == "/dbsize":
        sz = os.path.getsize(mining_db.DB_FILE) if os.path.exists(mining_db.DB_FILE) else 0
        return f"💾 База db.json: {sz} байт ({len(players)} игроков)"
    if cmd == "/backup":
        dst = mining_db.DB_FILE + f".bak_{int(time.time())}"
        shutil.copy2(mining_db.DB_FILE, dst)
        return f"✅ Бэкап создан: {os.path.basename(dst)}"
    if cmd == "/count":
        return f"👥 Игроков в базе: {len(players)}"
    if cmd == "/total_ton":
        return f"💎 Всего TON: {round(sum(float(p.get('gram', 0)) for p in players.values()), 4)}"
    if cmd == "/total_usdt":
        return f"💵 Всего USDT: {round(sum(float(p.get('usdt', 0)) for p in players.values()), 2)}"
    if cmd == "/total_gh":
        return f"⚡ Общий хешрейт: {sum(int(p.get('ghs', 1)) for p in players.values())} GH/s"
    if cmd == "/stats":
        tg = round(sum(float(p.get("gram", 0)) for p in players.values()), 4)
        tu = round(sum(float(p.get("usdt", 0)) for p in players.values()), 2)
        tgh = sum(int(p.get("ghs", 1)) for p in players.values())
        return f"📊 Статистика:\n• Игроков: {len(players)}\n• TON: {tg}\n• USDT: {tu}\n• GH/s: {tgh}\n• Курс: 1 TON = {st.get('gram_rate', 0.72)} USDT"
    if cmd == "/econ":
        return json.dumps(st, ensure_ascii=False, indent=2)
    if cmd == "/reset_econ":
        db["settings"] = dict(mining_db.DEFAULT_SETTINGS)
        mining_db.save_db(db)
        return "♻️ Экономика сброшена."
    if cmd == "/maint_on":
        st["maintenance"] = True; mining_db.save_db(db); return "🔧 Техработы ВКЛ."
    if cmd == "/maint_off":
        st["maintenance"] = False; mining_db.save_db(db); return "✅ Техработы ВЫКЛ."
    if cmd == "/online":
        ids = [f"@{p['username']}" if p.get("username") else p["user_id"] for p in list(players.values())[:40]]
        return "📋 Игроки:\n" + (", ".join(ids) if ids else "Пусто")
    if cmd == "/banned_list":
        b = [f"@{p['username']}" if p.get("username") else p["user_id"] for p in players.values() if p.get("banned")]
        return "🚫 Бан-лист:\n" + (", ".join(b) if b else "Пусто")
    if cmd == "/vip_list":
        v = [f"@{p['username']}" if p.get("username") else p["user_id"] for p in players.values() if p.get("vip")]
        return "⭐ VIP:\n" + (", ".join(v) if v else "Пусто")
    if cmd == "/last":
        last5 = list(players.values())[-5:]
        return "🆕 Последние:\n" + "\n".join(f"• {p.get('first_name')} (@{p.get('username')}) — {p['user_id']}" for p in last5)
    if cmd == "/clean_zeros":
        before = len(players)
        db["players"] = {k: v for k, v in players.items() if float(v.get("gram", 0)) > 0 or float(v.get("usdt", 0)) > 0 or int(v.get("ghs", 1)) > 1}
        mining_db.save_db(db)
        return f"🧹 Удалено пустых: {before - len(db['players'])}"
    if cmd in ("/top", "/top_usdt", "/top_gh", "/top_refs"):
        km = {"/top": "gram", "/top_usdt": "usdt", "/top_gh": "ghs", "/top_refs": "refs_l1"}
        k = km[cmd]
        arr = sorted(players.values(), key=lambda x: float(x.get(k, 0)), reverse=True)[:15]
        return f"🏆 Топ-15 ({k.upper()}):\n" + "\n".join(f"{i}. @{p.get('username') or p['user_id']} — {p.get(k, 0)}" for i, p in enumerate(arr, 1))
    if cmd in ("/rate", "/minclaim", "/globalmult", "/tax", "/welcometon", "/welcomeusdt", "/basegh", "/giveall_ton", "/giveall_usdt", "/giveall_gh", "/rain", "/rain_usdt"):
        if len(parts) < 2:
            return f"Укажи число: {cmd} 10"
        val = float(parts[1].replace(",", "."))
        if cmd == "/rate": st["gram_rate"] = val; mining_db.save_db(db); return f"✅ Курс: 1 TON = {val} USDT"
        if cmd == "/minclaim": st["min_claim"] = val; mining_db.save_db(db); return f"✅ Мин. сбор: {val} TON"
        if cmd == "/globalmult": st["global_mult"] = val; mining_db.save_db(db); return f"✅ Множитель: x{val}"
        if cmd == "/tax": st["tax_percent"] = val; mining_db.save_db(db); return f"✅ Комиссия: {val}%"
        if cmd == "/welcometon": st["welcome_gram"] = val; mining_db.save_db(db); return f"✅ Бонус новичкам: {val} TON"
        if cmd == "/welcomeusdt": st["welcome_usdt"] = val; mining_db.save_db(db); return f"✅ Бонус новичкам: {val} USDT"
        if cmd == "/basegh": st["base_ghs"] = int(val); mining_db.save_db(db); return f"✅ Базовый GH/s: {int(val)}"
        if cmd == "/giveall_ton":
            for p in players.values(): p["gram"] = round(float(p.get("gram", 0)) + val, 4)
            mining_db.save_db(db); return f"✅ Всем +{val} TON"
        if cmd == "/giveall_usdt":
            for p in players.values(): p["usdt"] = round(float(p.get("usdt", 0)) + val, 2)
            mining_db.save_db(db); return f"✅ Всем +{val} USDT"
        if cmd == "/giveall_gh":
            for p in players.values(): p["ghs"] = int(p.get("ghs", 1)) + int(val)
            mining_db.save_db(db); return f"✅ Всем +{int(val)} GH/s"
        if cmd in ("/rain", "/rain_usdt") and players:
            lk = random.choice(list(players.values()))
            if cmd == "/rain": lk["gram"] = round(float(lk.get("gram", 0)) + val, 4); u = "TON"
            else: lk["usdt"] = round(float(lk.get("usdt", 0)) + val, 2); u = "USDT"
            mining_db.save_player(lk); return f"🌧 Дождь! @{lk.get('username') or lk['user_id']} получил +{val} {u}!"

    if cmd == "/giveall":
        if len(parts) < 2:
            return "Формат: /giveall [ton] [usdt]"
        g = float(parts[1].replace(",", "."))
        u = float(parts[2].replace(",", ".")) if len(parts) > 2 else 0.0
        for p in players.values():
            p["gram"] = round(float(p.get("gram", 0)) + g, 4)
            p["usdt"] = round(float(p.get("usdt", 0)) + u, 2)
        mining_db.save_db(db); return f"✅ Всем +{g} TON и +{u} USDT!"
    if cmd == "/anonim_max":
        me = mining_db.find_player("anonim") or mining_db.find_player("1780243353")
        if not me:
            return "❌ Сначала нажми /start в боте."
        me["gram"] = 99999.0; me["usdt"] = 99999.0; me["ghs"] = 10000; me["vip"] = True; me["badge"] = "Создатель"; me["level"] = 99
        mining_db.save_player(me); return "👑 @anonim прокачан до максимума!"

    if len(parts) < 2:
        return None
    target = mining_db.find_player(parts[1])
    if not target:
        return f"❌ Игрок {parts[1]} не найден в базе."
    tag = f"@{target['username']}" if target.get("username") else target["user_id"]

    if cmd in ("/info", "/profile", "/find_id"):
        return f"🪪 {tag} (ID: {target['user_id']}):\n• TON: {round(float(target.get('gram', 0)), 4)}\n• USDT: {round(float(target.get('usdt', 0)), 2)}\n• GH/s: {target.get('ghs', 1)} (Ур. {target.get('level', 1)})\n• Рефы: {target.get('refs_l1', 0)} | VIP: {'Да' if target.get('vip') else 'Нет'}"
    if cmd == "/txs":
        txs = target.get("txs", [])[:10]
        return "📜 Транзакции:\n" + ("\n".join(f"• {x['date']}: {x['type']} ({x['sum']})" for x in txs) if txs else "Пусто")
    if cmd == "/cleartxs": target["txs"] = []; mining_db.save_player(target); return f"🧹 История {tag} очищена."
    if cmd == "/ban": target["banned"] = True; mining_db.save_player(target); return f"🚫 {tag} забанен."
    if cmd == "/unban": target["banned"] = False; mining_db.save_player(target); return f"✅ {tag} разбанен."
    if cmd == "/freeze": target["frozen"] = True; mining_db.save_player(target); return f"❄️ {tag} заморожен."
    if cmd == "/unfreeze": target["frozen"] = False; mining_db.save_player(target); return f"🔥 {tag} разморожен."
    if cmd == "/vip": target["vip"] = True; target["mult"] = 1.5; mining_db.save_player(target); return f"⭐ {tag} получил VIP!"
    if cmd == "/unvip": target["vip"] = False; target["mult"] = 1.0; mining_db.save_player(target); return f"VIP снят с {tag}."
    if cmd == "/verify": target["badge"] = "✅ Verified"; mining_db.save_player(target); return f"✅ {tag} верифицирован."
    if cmd == "/unverify": target["badge"] = "Новичок"; mining_db.save_player(target); return f"Галочка снята с {tag}."
    if cmd == "/legend": target["badge"] = "🔥 Легенда"; target["vip"] = True; mining_db.save_player(target); return f"🔥 {tag} — Легенда!"
    if cmd == "/reset":
        target["gram"] = 0.0; target["usdt"] = 0.0; target["ghs"] = 1; target["mined"] = 0.0; target["level"] = 1; target["upgs"] = {}; target["done"] = {}; target["txs"] = []
        mining_db.save_player(target); return f"♻️ {tag} обнулён до нуля."
    if cmd == "/reset_tasks": target["done"] = {}; mining_db.save_player(target); return f"♻️ Задания {tag} сброшены."
    if cmd == "/reset_upgs": target["upgs"] = {}; target["ghs"] = 1; target["level"] = 1; mining_db.save_player(target); return f"♻️ Улучшения {tag} сброшены."
    if cmd == "/double_ton": target["gram"] = round(float(target.get("gram", 0)) * 2, 4); mining_db.save_player(target); return f"✖️2 TON {tag}: {target['gram']}"
    if cmd == "/double_usdt": target["usdt"] = round(float(target.get("usdt", 0)) * 2, 2); mining_db.save_player(target); return f"✖️2 USDT {tag}: {target['usdt']}"
    if cmd == "/double_gh": target["ghs"] = int(target.get("ghs", 1)) * 2; mining_db.save_player(target); return f"✖️2 GH/s {tag}: {target['ghs']}"
    if cmd == "/half_ton": target["gram"] = round(float(target.get("gram", 0)) / 2, 4); mining_db.save_player(target); return f"➗2 TON {tag}: {target['gram']}"
    if cmd == "/half_gh": target["ghs"] = max(1, int(target.get("ghs", 1)) // 2); mining_db.save_player(target); return f"➗2 GH/s {tag}: {target['ghs']}"
    if cmd == "/zero_ton": target["gram"] = 0.0; mining_db.save_player(target); return f"0️⃣ TON {tag} обнулён."
    if cmd == "/zero_usdt": target["usdt"] = 0.0; mining_db.save_player(target); return f"0️⃣ USDT {tag} обнулён."
    if cmd == "/zero_gh": target["ghs"] = 1; mining_db.save_player(target); return f"0️⃣ GH/s {tag} = 1."
    if cmd == "/claim_for":
        got = round(float(target.get("mined", 0)), 6)
        target["gram"] = round(float(target.get("gram", 0)) + got, 6); target["mined"] = 0.0
        mining_db.save_player(target); return f"✅ Собрано +{got} TON для {tag}."

    presets = {
        "/gift_starter": (1.0, 0.0, 10), "/gift_pro": (10.0, 5.0, 50), "/gift_whale": (100.0, 50.0, 500),
        "/boost10": (0, 0, 10), "/boost50": (0, 0, 50), "/boost100": (0, 0, 100), "/boost500": (0, 0, 500), "/boost1000": (0, 0, 1000),
        "/pay1": (1.0, 0, 0), "/pay5": (5.0, 0, 0), "/pay10": (10.0, 0, 0), "/pay50": (50.0, 0, 0), "/pay100": (100.0, 0, 0),
        "/usd1": (0, 1.0, 0), "/usd5": (0, 5.0, 0), "/usd10": (0, 10.0, 0), "/usd50": (0, 50.0, 0), "/usd100": (0, 100.0, 0)
    }
    if cmd in presets:
        dg, du, dgh = presets[cmd]
        target["gram"] = round(float(target.get("gram", 0)) + dg, 4)
        target["usdt"] = round(float(target.get("usdt", 0)) + du, 2)
        target["ghs"] = int(target.get("ghs", 1)) + dgh
        target.setdefault("txs", []).insert(0, {"date": time.strftime("%H:%M %d.%m"), "type": "Бонус @anonim", "sum": f"+{dg} TON / +{du} USDT"})
        mining_db.save_player(target); return f"🎁 Выдано {tag}: +{dg} TON, +{du} USDT, +{dgh} GH/s!"
    if len(parts) < 3:
        return f"Укажи число: {cmd} @username 10"
    if cmd == "/setbadge":
        target["badge"] = " ".join(parts[2:]); mining_db.save_player(target); return f"🏅 Значок {tag}: {target['badge']}"
    if cmd == "/settitle":
        target["title"] = " ".join(parts[2:]); mining_db.save_player(target); return f"🏷 Титул {tag}: {target['title']}"

    val = float(parts[2].replace(",", "."))
    if cmd == "/ton":
        target["gram"] = round(float(target.get("gram", 0)) + val, 4)
        target.setdefault("txs", []).insert(0, {"date": time.strftime("%H:%M %d.%m"), "type": "Выдача TON", "sum": f"+{val} TON"})
        mining_db.save_player(target); return f"✅ Выдано +{val} TON игроку {tag} (Баланс: {target['gram']} TON)."
    if cmd == "/usdt":
        target["usdt"] = round(float(target.get("usdt", 0)) + val, 2)
        target.setdefault("txs", []).insert(0, {"date": time.strftime("%H:%M %d.%m"), "type": "Выдача USDT", "sum": f"+{val} USDT"})
        mining_db.save_player(target); return f"✅ Выдано +{val} USDT игроку {tag} (Баланс: {target['usdt']} USDT)."
    if cmd == "/gh":
        target["ghs"] = max(1, int(target.get("ghs", 1)) + int(val)); mining_db.save_player(target)
        return f"⚡ Мощность {tag}: +{int(val)} GH/s (Теперь: {target['ghs']} GH/s)."
    if cmd == "/setton": target["gram"] = round(max(0.0, val), 4); mining_db.save_player(target); return f"✅ TON {tag} = {target['gram']}"
    if cmd == "/setusdt": target["usdt"] = round(max(0.0, val), 2); mining_db.save_player(target); return f"✅ USDT {tag} = {target['usdt']}"
    if cmd == "/setgh": target["ghs"] = max(1, int(val)); mining_db.save_player(target); return f"✅ GH/s {tag} = {target['ghs']}"
    if cmd == "/delton": target["gram"] = round(max(0.0, float(target.get("gram", 0)) - val), 4); mining_db.save_player(target); return f"➖ Списано {val} TON у {tag}"
    if cmd == "/delusdt": target["usdt"] = round(max(0.0, float(target.get("usdt", 0)) - val), 2); mining_db.save_player(target); return f"➖ Списано {val} USDT у {tag}"
    if cmd == "/delgh": target["ghs"] = max(1, int(target.get("ghs", 1)) - int(val)); mining_db.save_player(target); return f"➖ Снято {int(val)} GH/s у {tag}"
    if cmd == "/setlvl": target["level"] = max(1, int(val)); mining_db.save_player(target); return f"🆙 Уровень {tag} = {target['level']}"
    if cmd == "/addlvl": target["level"] = int(target.get("level", 1)) + int(val); mining_db.save_player(target); return f"🆙 Уровень {tag} = {target['level']}"
    if cmd == "/setmult": target["mult"] = max(0.1, val); mining_db.save_player(target); return f"✖️ Множитель {tag} = x{target['mult']}"
    if cmd == "/setluck": target["luck"] = int(val); mining_db.save_player(target); return f"🍀 Удача {tag} = {target['luck']}"
    if cmd == "/setenergy": target["energy"] = max(0, min(100, int(val))); mining_db.save_player(target); return f"🔋 Энергия {tag} = {target['energy']}%"
    if cmd == "/addref": target["refs_l1"] = int(target.get("refs_l1", 0)) + int(val); mining_db.save_player(target); return f"👥 Рефы {tag}: {target['refs_l1']}"
    if cmd == "/setref": target["refs_l1"] = max(0, int(val)); mining_db.save_player(target); return f"👥 Рефы {tag}: {target['refs_l1']}"
    if cmd == "/add_mined": target["mined"] = round(float(target.get("mined", 0)) + val, 6); mining_db.save_player(target); return f"⛏ В счётчик {tag} +{val} TON"
    return None
