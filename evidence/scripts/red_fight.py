"""Walk to Red on Mount Silver Summit, fight him, then save."""
import sys, json, time, re
sys.path.insert(0, "tools"); sys.path.insert(0, "/tmp")
import playlib as p, bot, gymlib as g

t0 = time.time()
def log(*a): print("%.0fs" % (time.time() - t0), *a, flush=True)

def A(payload, why):
    try:
        return p.act(payload, why) or {}
    except Exception as e:
        log(" act err:", repr(e)[:140]); time.sleep(1); return {}

def short_pp(m):
    mm = re.search(r"(\d+)\s*/\s*(\d+)\s*$", str(m).strip())
    return int(mm.group(1)) if mm else 0

BENCH_ORDER = ["MEWTWO", "HO-OH", "LUGIA", "GRAVELER", "DONPHAN", "FERALIGATR"]

def bench_choice(s, me):
    team = [m for m in (s.get("team") or []) if isinstance(m, dict)]
    by = {m.get("name"): m for m in team}
    for n in BENCH_ORDER:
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
    log("  %s Lv%s %s vs %s Lv%s %s" % (me.get("name"), me.get("level"), me.get("hp"), foe.get("name"), foe.get("level"), foe.get("hp")))
    # Keep Feraligatr's PP: switch him out at once if anyone else can fight.
    if str(me.get("name")) == "FERALIGATR":
        alt = bench_choice(s, me)
        if alt:
            r = A({"type": "switch", "pokemon": alt["id"]}, "Switch to %s." % alt.get("name"))
            log("  switch-away ->", alt.get("name"), r.get("ok"))
            return
    if cur > 0 and cur * 100 <= mx * 38:
        if heal_item(s, me): return
    moves = [m for m in bot.parse_moves(me) if m["pp"] > 0]
    if not moves:
        alt = bench_choice(s, me)
        if alt:
            r = A({"type": "switch", "pokemon": alt["id"]}, "Switch to %s." % alt.get("name"))
            log("  switch ->", alt.get("name"), r.get("ok"), str(r.get("detail") or r.get("error"))[:80])
            return
        moves = [{"id": "move:165", "name": "Struggle"}]
    mv, sc = bot.choose_move(me, foe, moves=moves)
    r = A({"type": "attack", "move": mv["id"]}, "Use %s." % mv.get("name"))
    log("  -> %s" % mv.get("name"))
    for x in (r.get("messages_since_last_call") or [])[-6:]: log("     ", str(x)[:120])
    if not r.get("ok"): log("   ERR:", json.dumps(r.get("error"))[:200])

# ---------- Phase 1: get to Red ----------
s = g.settle2(log=log)
log("start:", g.kind(s), g.pos(s))
tgt = g.interact_targets(s)
log("targets:", tgt[:5])
pid = None
for t in tgt:
    if "Red" in t:
        pid = t.split(" = ")[0].strip()
if not pid:
    pid = "person:0"
log("Red target:", pid)

r = A({"type": "go_to", "target": pid, "accept_one_way": True}, "Walk to Red.")
log("goto:", r.get("ok"), str(r.get("detail") or r.get("error"))[:160])

# ---------- Phase 2: fight ----------
end = time.time() + 2400
while time.time() < end:
    s = g.st()
    k = g.kind(s)
    if k == "battle_command":
        battle_turn(s); continue
    if k == "overworld":
        log("OVERWORLD", g.pos(s)); break
    if str(k).startswith("dialogue"):
        r = A({"type": "advance_dialogue"}, "Advance.")
        for x in (r.get("messages_since_last_call") or [])[-5:]: log("     ", str(x)[:140])
        continue
    if k == "yes_no":
        r = A({"type": "choose", "entry": "option:no"}, "No.")
        log("yesno -> no:", r.get("ok"))
        continue
    if k in ("menu:main_menu",) or str(k).startswith("press_to_continue") or str(k).startswith("intro:"):
        r = A({"type": "press", "button": "a"}, "Press A.")
        log("press a:", k, r.get("ok")); continue
    if k == "viewer:hall_of_fame_register":
        r = A({"type": "watch_hall_of_fame"}, "Hall of Fame.")
        log("hof:", r.get("ok")); continue
    if k == "animation:credits":
        r = A({"type": "press", "button": "start"}, "Skip credits.")
        log("credits:", r.get("ok")); continue
    if k == "intro:title_screen":
        r = A({"type": "continue_game"}, "Continue.")
        log("title:", r.get("ok")); continue
    log("other screen:", k, json.dumps(s.get("screen"))[:200])
    time.sleep(1)

s = g.st()
log("FINAL kind:", g.kind(s), "| pos:", g.pos(s))
for m in g.team(s): log("  team:", m)
log("money:", s.get("money"))
if g.kind(s) == "overworld":
    ts = g.interact_targets(s)
    log("targets after:", ts[:6])
    r = A({"type": "save_game"}, "Save.")
    log("save:", r.get("ok"), str(r.get("detail") or r.get("error"))[:100])
log("DONE")
