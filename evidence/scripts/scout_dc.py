import sys, json, time
sys.path.insert(0, "tools"); sys.path.insert(0, "/tmp")
import gymlib as g, playlib as p
def log(*a): print("%6.0fs" % (time.time()-T0), *a, flush=True)
T0 = time.time()
s = g.st(); log("start", g.kind(s), g.pos(s))
t0 = time.time()
arrived = False
while time.time() - t0 < 420 and not arrived:
    s = g.settle2(log=log)
    if "Diglett" in str((s.get("position") or {}).get("map")):
        arrived = True; break
    r = p.act({"type": "go_to", "target": "Diglett's Cave", "accept_one_way": True}, "Go to Diglett's Cave.")
    log("go:", r.get("ok"), str(r.get("detail"))[:140], "| err:", json.dumps(r.get("error"))[:160])
    s = g.st(); log("  pos:", g.pos(s), g.kind(s))
    if r.get("ok"):
        s2 = g.settle2(log=log); log("  after settle:", g.pos(s2))
        break
s = g.st(); log("PRE-END:", g.kind(s), g.pos(s))
if g.kind(s) == "overworld":
    ts = g.interact_targets(s)
    log("interact:", json.dumps(ts)[:600])
    log("exits:", json.dumps(s.get("exits"))[:500])
