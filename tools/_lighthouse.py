import sys, json, re, time
sys.path.insert(0, "tools")
import bot, playlib as p

t0 = time.time()
def log(*a): print("%.0fs" % (time.time() - t0), *a, flush=True)

DEADLINE = float(sys.argv[1]) if len(sys.argv) > 1 else 100.0
ORDER = ["1F", "2F", "3F", "4F", "5F", "Light Room"]

def floor_of(st):
    m = (st.get("position") or {}).get("map") or ""
    for f in ORDER:
        if m.endswith(f) or ("Lighthouse " + f) in m or ("Lighthouse " + f + ")") in m:
            return f
    return "?"

def next_warp(st):
    cur = floor_of(st)
    idx = ORDER.index(cur) if cur in ORDER else -1
    for e in (st.get("exits") or []):
        m = re.match(r"(warp:\d+) ", e)
        if not m: continue
        tok = m.group(1)
        if "blocked_by_scene" in e: continue
        for f in ORDER[idx + 1:]:
            if ("Lighthouse " + f) in e or ("Lighthouse " + f + ")") in e:
                return tok, f
    return None, None

for step in range(14):
    if time.time() - t0 > DEADLINE:
        break
    st = p.state()
    if (st.get("screen") or {}).get("kind") != "overworld":
        st, k = bot.settle(verbose=True, max_steps=150); log("settle:", k)
        continue
    if floor_of(st) == "Light Room":
        break
    tok, f = next_warp(st)
    if not tok:
        log("no next warp from", floor_of(st), json.dumps(st.get("exits"))[:400]); break
    st, ok, last = bot.walk(tok, verbose=False, max_loops=3)
    log("climb", floor_of(st), "via", tok, "->", ok, json.dumps(st.get("position")), (st.get("screen") or {}).get("kind"))
    if (st.get("screen") or {}).get("kind") != "overworld":
        st, k = bot.settle(verbose=True, max_steps=150); log("settle:", k)

st = p.state()
log("END pos:", json.dumps(st.get("position")), "kind:", (st.get("screen") or {}).get("kind"))
log("team:", [(m.get("name"), m.get("level"), m.get("hp")) for m in (st.get("team") or []) if isinstance(m, dict)], "money:", st.get("money"))
log("people:", json.dumps(st.get("people"))[:500])
log("exits:", json.dumps(st.get("exits"))[:500])
