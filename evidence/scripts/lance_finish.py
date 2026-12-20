"""Finish Champion Lance battle + end screens; save at overworld."""
import sys, json, time, re
sys.path.insert(0, "tools"); sys.path.insert(0, "/tmp")
import playlib as p, bot, gymlib as g

t0 = time.time()
def log(*a): print("%.0fs" % (time.time() - t0), *a, flush=True)

def full(): return g.st()

def A(payload, why):
    try:
        return p.act(payload, why) or {}
    except Exception as e:
        log(" act err:", repr(e)[:140]); time.sleep(1); return {}

def short_pp(m):
    mm = re.search(r"(\d+)\s*/\s*(\d+)\s*$", str(m).strip())
    return int(mm.group(1)) if mm else 0

def bench_choice(s, me):
    order = ["MEWTWO", "LUGIA", "HO-OH", "GRAVELER", "DONPHAN", "FERALIGATR"]
    team = [m for m in (s.get("team") or []) if isinstance(m, dict)]
    by = {m.get("name"): m for m in team}
    for n in order:
        m = by.get(n)
        if not m or m.get("id") == me.get("id"): continue
        cur, mx = g.hp_frac(m)
        if cur <= 0: continue
        if any(short_pp(x) > 0 for x in (m.get("moves") or [])):
            return m
    return None

def heal_item(s, me):
    bagtxt = str((s.get("bag") or {}).get("medicine") or "")
    for it_name, it in (("Full Restore", "item:23"), ("Max Potion", "item:24"), ("Hyper Potion", "item:25")):
        if (it + " ") in bagtxt:
            r = A({"type": "use_item", "item": it, "target": me["id"]}, "Heal %s." % me.get("name"))
            log("  heal-item", it_name, r.get("ok"), str(r.get("detail") or r.get("error"))[:80])
            return True
    return False

def battle_turn(s):
    me, foes = bot.battle_info(s)
    if not me or not foes: return
    foe = foes[0]
    cur, mx = g.hp_frac(me)
    log("  %s %s vs %s %s" % (me.get("name"), me.get("hp"), foe.get("name"), foe.get("hp")))
    if cur > 0 and cur * 100 <= mx * 35:
        if heal_item(s, me): return
    moves = [m for m in bot.parse_moves(me) if m["pp"] > 0]
    if not moves:
        alt = bench_choice(s, me)
        if alt:
            r = A({"type": "switch", "pokemon": alt["id"]}, "Switch to %s." % alt.get("name"))
            log("  switch ->", alt.get("name"), r.get("ok"), str(r.get("detail") or r.get("error"))[:80])
            for m in (r.get("messages_since_last_call") or [])[-6:]: log("     ", str(m)[:120])
            return
        moves = [{"id": "move:165", "name": "Struggle"}]
    mv, sc = bot.choose_move(me, foe, moves=moves)
    r = A({"type": "attack", "move": mv["id"]}, "Use %s." % mv.get("name"))
    for x in (r.get("messages_since_last_call") or [])[-6:]: log("     ", str(x)[:120])
    if not r.get("ok"): log("   ERR:", json.dumps(r.get("error"))[:200])

while time.time() - t0 < 1500:
    s = full()
    k = g.kind(s)
    if k == "battle_command":
        battle_turn(s); continue
    if k == "overworld":
        log("OVERWORLD", g.pos(s)); break
    if k == "viewer:hall_of_fame_register":
        r = A({"type": "watch_hall_of_fame"}, "Watch the Hall of Fame.")
        log("hof:", r.get("ok"), str(r.get("detail") or r.get("error"))[:80]); continue
    if k == "animation:credits":
        r = A({"type": "press", "button": "start"}, "Skip credits.")
        log("credits:", r.get("ok")); continue
    if k == "intro:title_screen":
        r = A({"type": "continue_game"}, "Continue from title.")
        if not r.get("ok"): A({"type": "press", "button": "a"}, "Press A.")
        log("title:", r.get("ok")); continue
    if k == "yes_no":
        r = A({"type": "choose", "entry": "option:yes"}, "Yes.")
        log("yesno:", r.get("ok")); continue
    if str(k).startswith("dialogue"):
        r = A({"type": "advance_dialogue"}, "Advance.")
        for x in (r.get("messages_since_last_call") or [])[-4:]: log("     ", str(x)[:120])
        continue
    if k in ("menu:main_menu", "press_to_continue") or str(k).startswith("press_to_continue") or str(k).startswith("intro:"):
        r = A({"type": "press", "button": "a"}, "Press A.")
        log("press a:", k, r.get("ok")); continue
    log("other screen:", k, json.dumps(s.get("screen"))[:160])
    time.sleep(1)

s = full()
log("FINAL kind:", g.kind(s), "| pos:", g.pos(s) if s.get("position") else None)
log("team:", g.team(s))
log("money:", s.get("money"))
if g.kind(s) == "overworld":
    r = A({"type": "save_game"}, "Save.")
    log("save:", r.get("ok"))
