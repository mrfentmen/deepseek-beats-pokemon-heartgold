import sys, json, time
sys.path.insert(0, "tools"); sys.path.insert(0, "/tmp")
import gymlib as g, playlib as p
def log(*a): print("%s" % " ".join(str(x) for x in a), flush=True)
s = g.st(); log("start:", g.kind(s), g.pos(s) if s.get("position") else "")
s = g.settle2(maxn=80, log=log)
log("END:", g.kind(s), g.pos(s) if s.get("position") else "", g.team(s), s.get("money"))
log("save:", p.act({"type": "save_game"}, "Save.").get("ok"))
