import sys, json, re, time
sys.path.insert(0, "tools"); sys.path.insert(0, "/tmp")
import bot, playlib as p, adv

D = {"north": (0,-1), "south": (0,1), "east": (1,0), "west": (-1,0)}
RX = re.compile(r"person:(\d+)(?:@\d+)? (.+?) \((trainer, not beaten)(?:, sees (\d+) tiles ahead)?\) at (\d+),(\d+)(?: \([^)]*\))?(?: facing (\w+))?")

def log(*a):
    print(*a, flush=True)

def parse(st):
    out = []
    for s in (st.get("people") or []) + (st.get("people_off_screen") or []):
        m = RX.search(s)
        if m:
            out.append(dict(pid=m.group(1), name=m.group(2), sees=int(m.group(4) or 0),
                            x=int(m.group(5)), y=int(m.group(6)), facing=m.group(7)))
    return out

max_it = int(sys.argv[1]) if len(sys.argv) > 1 else 200
for it in range(max_it):
    st = p.call("get_state", {"detail": "full"})
    k = (st.get("screen") or {}).get("kind")
    if k in ("dialogue:field", "yes_no"):
        st = adv.adv(); continue
    if k != "overworld":
        st, kind = bot.settle(verbose=False, max_steps=250)
        log("  battle settled ->", (st.get("screen") or {}).get("kind"))
        st2 = p.call("get_state", {"detail": "full"})
        log("   team:", [(m.get("name"), m.get("level"), m.get("hp")) for m in (st2.get("team") or []) if isinstance(m, dict)])
        continue
    trs = parse(st)
    if not trs:
        log("it", it, "no trainers left"); break
    pos = st.get("position"); px, py = pos["x"], pos["y"]
    cands = []
    for t in trs:
        if t["sees"] and t["facing"]:
            dx, dy = D[t["facing"]]
            for i in range(1, t["sees"]+1):
                cands.append((abs(t["x"]+dx*i-px)+abs(t["y"]+dy*i-py), t["x"]+dx*i, t["y"]+dy*i, t["name"], t["pid"]))
    if cands:
        cands.sort()
        _, tx, ty, nm, pid = cands[0]
        r = p.act({"type": "go_to", "x": tx, "y": ty}, "Step into %s's sight." % nm)
    else:
        t = sorted(trs, key=lambda t: abs(t["x"]-px)+abs(t["y"]-py))[0]
        nm = t["name"]; pid = t["pid"]
        r = p.act({"type": "interact", "target": "person:%s" % pid}, "Talk to %s." % nm)
    log("it", it, r.get("ok"), str(r.get("detail") or r.get("error"))[:90], "|", nm, "| scr:", (r.get("screen") or {}).get("kind"))

st = p.call("get_state", {"detail": "full"})
log("FINAL pos:", st.get("position"), "| screen:", (st.get("screen") or {}).get("kind"))
for s in (st.get("people") or []) + (st.get("people_off_screen") or []):
    if "not beaten" in s: log("LEFT:", s)
log("team:", [(m.get("name"), m.get("level"), m.get("hp")) for m in (st.get("team") or []) if isinstance(m, dict)])
log("money:", st.get("money"))
log("DONE")
