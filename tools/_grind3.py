import sys, json, time, re
sys.path.insert(0, "tools")
import bot, playlib as p
t0=time.time()
def log(*a): print("%.0fs" % (time.time()-t0), *a, flush=True)
def show(res):
    for m in (res.get("messages_since_last_call") or []):
        s = str(m).replace("\n", " ")
        if "grew to Lv" in s or "learned" in s or "forgot" in s or "defeated" in s or "got $" in s or "sent out" in s:
            log("   ", s[:120])
def settle_any():
    st = p.state()
    if (st.get("screen") or {}).get("kind") != "overworld":
        st, k = bot.settle(verbose=False, max_steps=100); log("settle ->", k)
    return st
targets = ["person:1", "person:7", "person:4", "person:3", "person:2", "person:5", "person:13"]
for target in targets:
    st = settle_any()
    if (st.get("screen") or {}).get("kind") != "overworld":
        log("STOP on", (st.get("screen") or {}).get("kind")); break
    team = {m.get("name"): m for m in (st.get("team") or []) if isinstance(m, dict)}
    cur, mx = p.hp(team.get("CROCONAW") or {})
    if cur < 15:
        log("CROCONAW low HP", cur, "/", mx, "- stop"); break
    st, ok, last = bot.walk(target, verbose=False, max_loops=4)
    show(last or {})
    st = settle_any()
    if (st.get("screen") or {}).get("kind") == "overworld":
        r = p.act({"type":"interact","target":target}, "Talk to %s." % target)
        show(r)
        st, k = bot.settle(verbose=False, max_steps=100); log(target, "->", k)
    else:
        log(target, "walk outcome:", (st.get("screen") or {}).get("kind"))
        st = settle_any()
    st = p.state()
    team = {m.get("name"): m for m in (st.get("team") or []) if isinstance(m, dict)}
    cw = team.get("CROCONAW") or {}
    log("  after", target, "| Lv", cw.get("level"), "HP", cw.get("hp"), "| money", st.get("money"), "| pos", json.dumps(st.get("position")))
st = p.state()
log("FINAL Lv", [(m.get("name"), m.get("level"), m.get("hp")) for m in (st.get("team") or []) if isinstance(m, dict)], "money", st.get("money"))
log("pos", json.dumps(st.get("position")), "kind", (st.get("screen") or {}).get("kind"))
log("people", json.dumps(st.get("people"))[:600])
