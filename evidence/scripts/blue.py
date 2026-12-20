import sys, json, time
sys.path.insert(0, "~/Desktop/pokemon-heartgold/tools"); sys.path.insert(0, "/tmp")
import playlib as p, bot


def _hp(m):
    try:
        a, b = str(m.get("hp", "0/1")).split("/")
        return int(a), int(b)
    except Exception:
        return 0, 1


def _move_id(me, name):
    for m in bot.parse_moves(me):
        if m["name"].upper() == name.upper() and m["pp"] > 0:
            return m["id"]
    return None


def _switch_target(st, want_name, cur_id):
    for m in (st.get("team") or []):
        if isinstance(m, dict) and str(m.get("name", "")).upper() == want_name.upper():
            cur, mx = _hp(m)
            if cur > 0 and m.get("id") != cur_id:
                return m.get("id")
    return None


def _atk(me, name, why=""):
    mid = _move_id(me, name)
    if mid:
        return {"type": "attack", "move": mid}, name
    return None


def choose(me, foe, st):
    mn = str(me.get("name", "")).upper()
    fn = str(foe.get("name", "")).upper()
    cur, mx = _hp(me)
    bag = (st.get("bag") or {}).get("medicine") or ""
    sw = None

    if fn == "GYARADOS":
        if mn == "FERALIGATR":
            if cur <= 110 and "Full Restore" in bag:
                return {"type": "use_item", "item": bot.find_item_id(st, "Full Restore"), "target": me.get("id")}, "Full Restore"
            a = _atk(me, "Ice Fang")
            if a:
                return a
        sw = "FERALIGATR"
    elif fn == "EXEGGUTOR":
        if mn == "HO-OH":
            a = _atk(me, "Fire Blast") or _atk(me, "Sacred Fire")
            if a:
                return a
        sw = "HO-OH"
    elif fn == "RHYDON":
        if mn == "FERALIGATR":
            a = _atk(me, "Surf")
            if a:
                return a
        sw = "FERALIGATR"
    elif fn == "MACHAMP":
        if mn == "HO-OH":
            a = _atk(me, "Extrasensory")
            if a:
                return a
        if mn == "FERALIGATR" and cur >= 140:
            a = _atk(me, "Surf")
            if a:
                return a
        sw = "HO-OH"
    elif fn == "ARCANINE":
        if mn == "FERALIGATR":
            a = _atk(me, "Surf")
            if a:
                return a
        sw = "FERALIGATR"
    elif fn == "PIDGEOT":
        if mn == "FERALIGATR":
            a = _atk(me, "Ice Fang")
            if a:
                return a
        sw = "FERALIGATR"

    if sw and sw != mn:
        tgt = _switch_target(st, sw, me.get("id"))
        if tgt:
            return {"type": "switch", "pokemon": tgt}, "switch " + sw

    mv, score, t = bot.pick_attack(me, [foe])
    if mv:
        return {"type": "attack", "move": mv["id"]}, mv["name"]
    return None


def smart_battle_loop(max_turns=60, verbose=True, use_potion_at=0.22, allow_catch=None, run_when=None):
    turns = 0
    while turns < max_turns:
        st = p.state()
        sc = st.get("screen") or {}
        if sc.get("kind") != "battle_command":
            return st
        me, foes = bot.battle_info(st)
        if not me or not foes:
            return st
        cur, mx = _hp(me)
        if cur <= 0:
            return st
        foe = foes[0]
        print(f"    [turn {turns+1}] {me.get('name')} {me.get('hp')} vs {foe.get('name')} {foe.get('hp')}", flush=True)
        plan = choose(me, foe, st)
        if not plan:
            return st
        act, why = plan
        r = p.act(act, why)
        msgs = r.get("messages_since_last_call") or []
        for m in msgs[-8:]:
            print("       ", str(m)[:120], flush=True)
        if not r.get("ok"):
            print("      ERR:", json.dumps(r.get("error"), ensure_ascii=False)[:250], flush=True)
            # fallback: plain attack with best move
            mv, score, t = bot.pick_attack(me, [foe])
            if mv and act.get("type") != "attack":
                r = p.act({"type": "attack", "move": mv["id"]}, "fallback attack " + mv["name"])
                for m in (r.get("messages_since_last_call") or [])[-6:]:
                    print("       ", str(m)[:120], flush=True)
                if not r.get("ok"):
                    print("      ERR2:", json.dumps(r.get("error"), ensure_ascii=False)[:250], flush=True)
                    return p.state()
            else:
                return p.state()
        turns += 1
    return p.state()


bot.battle_loop = smart_battle_loop
