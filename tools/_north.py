import sys, json, time
sys.path.insert(0, "tools")
import bot, playlib as p
t0 = time.time()
def log(*a): print("%.0fs" % (time.time()-t0), *a, flush=True)
while time.time() - t0 < 210:
    st = p.state()
    if (st.get("screen") or {}).get("kind") != "overworld":
        st, k = bot.settle(verbose=False)
        team = {m.get("name"): m for m in (st.get("team") or []) if isinstance(m, dict)}
        cw = team.get("CROCONAW") or {}
        log("battle ->", k, "| Lv", cw.get("level"), "HP", cw.get("hp"), "| pos", json.dumps(st.get("position")))
        if (st.get("position") or {}).get("map", "").startswith("Route 36"): break
        continue
    st, ok, last = bot.walk("exit:north", verbose=False, max_loops=2)
    log("walk north:", ok, json.dumps(st.get("position")), (st.get("screen") or {}).get("kind"))
st = p.state()
log("END", json.dumps(st.get("position")), (st.get("screen") or {}).get("kind"))
log("team", [(m.get("name"), m.get("level"), m.get("hp")) for m in (st.get("team") or []) if isinstance(m, dict)], "money", st.get("money"))
for a in (st.get("actions") or []):
    if isinstance(a, dict) and a.get("type") == "go_to":
        t = a.get("target")
        for x in (t if isinstance(t, list) else [t]): log("  ", x)
