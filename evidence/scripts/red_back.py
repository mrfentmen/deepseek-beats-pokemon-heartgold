import sys, json, time
sys.path.insert(0, "tools"); sys.path.insert(0, "/tmp")
import gymlib as g, playlib as p
t0 = time.time()
def log(*a): print("[%4.0f]" % (time.time() - t0), *a, flush=True)
quiet = lambda *a, **k: None
s = g.settle2(log=quiet)
log("start", g.kind(s), g.pos(s))
for i in range(16):
    g.settle2(log=quiet)
    r = p.act({"type": "go_to", "target": "Mt. Silver", "accept_one_way": True, "on_repel_end": "reapply"}, "Go to Mt. Silver.")
    log("goto:", r.get("ok"), str(r.get("detail") or r.get("error"))[:160])
    if r.get("ok"):
        break
    if (r.get("error") or {}).get("code") != "INTERRUPTED":
        break
s = g.settle2(log=quiet)
log("now:", g.kind(s), g.pos(s))
if "Mt. Silver" in g.pos(s) and "Cave" not in g.pos(s):
    g.goto("warp:1", log=log)
    s = g.settle2(log=quiet)
    log("in:", g.pos(s))
    r = p.act({"type": "heal"}, "Heal team.")
    log("heal:", r.get("ok"), str(r.get("detail") or r.get("error"))[:80])
    s = g.settle2(log=quiet); s = g.settle2(log=quiet)
    log("team:", [(m.get("name"), m.get("level"), m.get("hp"), m.get("moves")) for m in (s.get("team") or []) if isinstance(m, dict)])
    r = p.act({"type": "save_game"}, "Save.")
    log("save:", r.get("ok"))
s = g.st()
log("FINAL:", g.kind(s), g.pos(s))
log("EXIT")
