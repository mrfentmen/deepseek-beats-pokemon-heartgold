import sys, json, time
sys.path.insert(0, "tools")
import bot, playlib as p
t0=time.time()
def log(*a): print("%.0fs" % (time.time()-t0), *a, flush=True)
def fight(target):
    st, ok, last = bot.walk(target, verbose=True, max_loops=3)
    cell = st.get("screen") or {}
    log("walk", target, ok, "|", cell.get("kind"), "|", json.dumps(st.get("position")))
    if cell.get("kind") != "overworld":
        st, k = bot.settle(verbose=True, max_steps=60); log("settle", k)
    st = p.state()
    if (st.get("screen") or {}).get("kind") == "overworld":
        r = p.act({"type":"interact","target":target}, "Talk to %s." % target)
        log("interact", target, r.get("ok"), (r.get("screen") or {}).get("kind"))
        st, k = bot.settle(verbose=True, max_steps=80); log("settle", k)
    return st
st = p.state()
if (st.get("screen") or {}).get("kind") != "overworld":
    st, k = bot.settle(verbose=True, max_steps=60); log("settle0", k)
if (st.get("position") or {}).get("map","").endswith("Pokecenter 1F"):
    st, ok, last = bot.walk("warp:0", verbose=False, max_loops=3); log("out center", ok, json.dumps(st.get("position")))
    if (st.get("screen") or {}).get("kind") != "overworld": st, k = bot.settle(verbose=False)
    st, ok, last = bot.walk("warp:2", verbose=False, max_loops=3); log("in gym", ok, json.dumps(st.get("position")))
    if (st.get("screen") or {}).get("kind") != "overworld": st, k = bot.settle(verbose=False)
for target in ("person:3", "person:4"):
    st = fight(target)
st = p.state()
log("FINAL", json.dumps(st.get("position")), "money", st.get("money"), "badges", st.get("badges"))
log("team", [(m.get("name"), m.get("level"), m.get("hp")) for m in (st.get("team") or []) if isinstance(m, dict)])
log("people", json.dumps(st.get("people"))[:500])
log("screen", json.dumps(st.get("screen"))[:200])
