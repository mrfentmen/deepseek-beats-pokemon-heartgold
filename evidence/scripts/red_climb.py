import sys, json, time
sys.path.insert(0, "tools"); sys.path.insert(0, "/tmp")
import gymlib as g
t0 = time.time()
def log(*a): print("[%4.0f]" % (time.time() - t0), *a, flush=True)
quiet = lambda *a, **k: None
for tgt in (sys.argv[1:] or ["Mount Silver Cave 2F"]):
    s = g.settle2(log=quiet)
    log("at", g.kind(s), g.pos(s), "-> goto", tgt)
    d = g.goto(tgt, log=log)
    s = g.settle2(log=log)
    log("now:", g.kind(s), g.pos(s))
    log("exits:", json.dumps(s.get("exits"))[:900] if s.get("exits") else None)
    log("people:", json.dumps(s.get("people"))[:300] if s.get("people") else None, "| off:", json.dumps(s.get("people_off_screen"))[:400] if s.get("people_off_screen") else None)
s = g.st()
log("FINAL:", g.kind(s), g.pos(s), g.team(s))
if g.kind(s) == "overworld":
    log("save:", g.p.act({"type": "save_game"}, "Save.").get("ok"))
