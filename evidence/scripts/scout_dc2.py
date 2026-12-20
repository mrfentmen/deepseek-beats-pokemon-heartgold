import sys, json, time
sys.path.insert(0, "tools"); sys.path.insert(0, "/tmp")
import gymlib as g, playlib as p
def log(*a): print("%6.0fs" % (time.time()-T0), *a, flush=True)
T0 = time.time()
s = g.settle2(log=log); log("start:", g.pos(s))
g.fly_to("Viridian City", log=log)
t0 = time.time()
arrived = False
while time.time() - t0 < 480:
    s = g.settle2(log=log)
    m = str((s.get("position") or {}).get("map") or "")
    if "Diglett" in m: arrived = True; break
    r = p.act({"type": "go_to", "target": "Diglett's Cave", "accept_one_way": True}, "Go to Diglett's Cave.")
    e = r.get("error") or {}
    log("go:", r.get("ok"), str(r.get("detail"))[:160], "| err:", json.dumps(e)[:180], "| pos:", g.pos(s) if s.get("position") else g.kind(s))
    if r.get("ok"):
        s2 = g.settle2(log=log); log("after ok settle:", g.pos(s2))
        arrived = True if "Diglett" in str((s2.get("position") or {}).get("map") or "") else arrived
        break
    if not r.get("ok") and e.get("code") != "INTERRUPTED":
        break
s = g.settle2(log=log) if g.kind() not in ("overworld",) else g.st()
log("PRE-END:", g.kind(s), g.pos(s) if s.get("position") else "")
if g.kind(s) == "overworld":
    log("interact:", json.dumps(g.interact_targets(s))[:500])
    for e in (s.get("exits") or [])[:6]: log("  EXIT:", str(e)[:150])
