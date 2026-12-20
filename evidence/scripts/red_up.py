import sys, json, time
sys.path.insert(0, "tools"); sys.path.insert(0, "/tmp")
import gymlib as g, playlib as p
t0 = time.time()
def log(*a): print("[%4.0f]" % (time.time() - t0), *a, flush=True)
quiet = lambda *a, **k: None
for tgt in sys.argv[1:]:
    for attempt in range(16):
        g.settle2(log=quiet)
        r = p.act({"type": "go_to", "target": tgt, "accept_one_way": True, "on_repel_end": "reapply"}, "Go to %s." % tgt)
        log("goto", tgt, ":", r.get("ok"), str(r.get("detail") or r.get("error"))[:200])
        if r.get("ok"): break
        if (r.get("error") or {}).get("code") != "INTERRUPTED": break
    s = g.settle2(log=quiet)
    log("now:", g.kind(s), g.pos(s))
    log("exits:", json.dumps(s.get("exits"))[:900] if s.get("exits") else None)
    log("people:", json.dumps(s.get("people"))[:400] if s.get("people") else None, "| off:", json.dumps(s.get("people_off_screen"))[:400] if s.get("people_off_screen") else None)
    log("team:", [(m.get("name"), m.get("level"), m.get("hp")) for m in (g.st().get("team") or []) if isinstance(m, dict)])
    log("repel_steps:", g.st().get("repel_steps"))
s = g.st()
log("FINAL:", g.kind(s), g.pos(s))
log("bag items:", (s.get("bag") or {}).get("items"))
if g.kind(s) == "overworld":
    log("save:", p.act({"type": "save_game"}, "Save.").get("ok"))
