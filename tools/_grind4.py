import sys, json, time
sys.path.insert(0, "tools")
import bot, playlib as p
t0 = time.time(); deadline = float(sys.argv[1]); targets = sys.argv[2:]
def log(*a): print("%.0fs" % (time.time()-t0), *a, flush=True)
def show(res):
    for m in (res.get("messages_since_last_call") or []):
        s = str(m).replace("\n", " ")
        if any(x in s for x in ("grew to Lv", "learned", "defeated", "got $")):
            log("   ", s[:120])
def settle_any():
    st = p.state()
    if (st.get("screen") or {}).get("kind") != "overworld":
        st, k = bot.settle(verbose=False, max_steps=100); log("settle ->", k)
    return st
for target in targets:
    if time.time() - t0 > deadline:
        log("time budget done"); break
    st = settle_any()
    if (st.get("screen") or {}).get("kind") != "overworld":
        log("STOP on", (st.get("screen") or {}).get("kind")); break
    team = {m.get("name"): m for m in (st.get("team") or []) if isinstance(m, dict)}
    cur, mx = p.hp(team.get("FERALIGATR") or {})
    if cur < 25:
        log("FERALIGATR low HP", cur, "/", mx, "- stop"); break
    st, ok, last = bot.walk(target, verbose=False, max_loops=3)
    if last: show(last)
    st = settle_any()
    if (st.get("screen") or {}).get("kind") == "overworld":
        r = p.act({"type": "interact", "target": target}, "Talk to %s." % target)
        show(r)
        st, k = bot.settle(verbose=False, max_steps=100); log(target, "->", k)
        if k != "overworld":
            st = settle_any()
    st = p.state()
    team = {m.get("name"): m for m in (st.get("team") or []) if isinstance(m, dict)}
    cw = team.get("FERALIGATR") or {}
    log("  after", target, "| Lv", cw.get("level"), "HP", cw.get("hp"), "| money", st.get("money"), "| pos", json.dumps(st.get("position")))
st = p.state()
log("END Lv", [(m.get("name"), m.get("level"), m.get("hp")) for m in (st.get("team") or []) if isinstance(m, dict)], "money", st.get("money"), "kind", (st.get("screen") or {}).get("kind"))
log("people", json.dumps(st.get("people"))[:500])
