"""Capture info + stats screenshots for every party Pokémon."""
import sys, json, time, os
sys.path.insert(0, "tools"); sys.path.insert(0, "/tmp")
import gymlib as g, playlib as p

out = "evidence/screenshots/red-2026-12-19"
os.makedirs(out, exist_ok=True)

def A(payload, why):
    r = p.act(payload, why) or {}
    time.sleep(0.3)
    return r

NAMES = ["mewtwo", "ho-oh", "lugia", "graveler", "donphan", "feraligatr"]

s = g.st(); print("start:", g.kind(s))
# already in viewer:summary on mewtwo page 4 (info); go back to party:field
for _ in range(6):
    k = g.kind()
    if k == "party:field":
        break
    if k == "viewer:summary":
        A({"type": "press", "button": "b"}, "Back.")
    elif k == "context_menu":
        A({"type": "press", "button": "b"}, "Back.")
    else:
        print("unexpected", k); break

for idx, nm in enumerate(NAMES):
    s = g.st()
    k = g.kind(s)
    if k != "party:field":
        print("not party:field:", k); break
    ents = [e for e in (s.get("screen") or {}).get("entries", []) if str(e.get("id", "")).startswith("mon:")]
    e = ents[idx]
    A({"type": "choose", "entry": e["id"]}, "Pick %s." % e["label"])
    A({"type": "choose", "entry": "option:summary"}, "Open summary.")
    s = g.st()
    if g.kind(s) != "viewer:summary":
        print("no summary for", nm, g.kind(s)); break
    a = "%s/2026-12-19-%s-info.png" % (out, nm)
    b = "%s/2026-12-19-%s-stats.png" % (out, nm)
    print(nm, "info:", p.screenshot(a))
    A({"type": "press", "button": "right"}, "Stats page.")
    print(nm, "stats:", p.screenshot(b))
    A({"type": "press", "button": "b"}, "Back to party.")
    s = g.st()
    if g.kind(s) == "context_menu":
        A({"type": "press", "button": "b"}, "Back to party.")
    print("  now:", g.kind())

# close party and start menu back to overworld
for _ in range(8):
    k = g.kind()
    if k == "overworld":
        break
    if k in ("party:field",):
        A({"type": "choose", "entry": "option:cancel"}, "Close party.")
    else:
        A({"type": "press", "button": "b"}, "Back.")
print("end:", g.kind(), g.pos())
