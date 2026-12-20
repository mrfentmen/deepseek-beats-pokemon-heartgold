import sys, json, time
sys.path.insert(0, "tools")
import bot, playlib as p
t0 = time.time(); deadline = float(sys.argv[1]); max_b = int(sys.argv[2])
target_lv = int(sys.argv[3]) if len(sys.argv) > 3 else 99
def log(*a): print("%.0fs" % (time.time()-t0), *a, flush=True)
st = p.state()
if (st.get("screen") or {}).get("kind") != "overworld":
    st, k = bot.settle(verbose=False); log("settle0", k)
battles = 0
while battles < max_b and time.time() - t0 < deadline:
    _st = p.state(); _tm = {m.get("name"): m for m in (_st.get("team") or []) if isinstance(m, dict)}
    if int((_tm.get("CROCONAW") or {}).get("level") or 0) >= target_lv: log("target level reached"); break
    try:
        r = p.act({"type": "find_encounter"}, "Find a wild battle.")
    except Exception as e:
        log("find_encounter error", repr(e)[:200]); break
    st = p.state()
    k = (st.get("screen") or {}).get("kind")
    if not r.get("ok"):
        log("find_encounter:", json.dumps(r.get("error"))[:200], json.dumps(r.get("detail"))[:100])
        if k == "overworld": break
    if k == "battle_command":
        st = bot.battle_loop(verbose=False, max_turns=8)
        st, k = bot.settle(verbose=False)
        battles += 1
        team = {m.get("name"): m for m in (st.get("team") or []) if isinstance(m, dict)}
        cw = team.get("CROCONAW") or {}
        log("battle", battles, "->", k, "| Lv", cw.get("level"), "HP", cw.get("hp"), "| money", st.get("money"), "| pos", json.dumps(st.get("position")))
        if k != "overworld" or int(cw.get("level") or 0) >= target_lv: break
    else:
        log("after find_encounter kind:", k, json.dumps(st.get("screen"))[:160])
        if k != "overworld":
            st, k = bot.settle(verbose=False); log("settle ->", k)
st = p.state()
log("END battles", battles, "| pos", json.dumps(st.get("position")), "| kind", (st.get("screen") or {}).get("kind"))
log("team", [(m.get("name"), m.get("level"), m.get("hp")) for m in (st.get("team") or []) if isinstance(m, dict)], "money", st.get("money"))
