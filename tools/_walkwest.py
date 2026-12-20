import sys, json, time
sys.path.insert(0, "tools")
import bot, playlib as p

t0 = time.time()
def log(*a): print("%.0fs" % (time.time() - t0), *a, flush=True)

DEADLINE = float(sys.argv[1]) if len(sys.argv) > 1 else 100.0
TARGET = sys.argv[2] if len(sys.argv) > 2 else "exit:west"

for i in range(25):
    if time.time() - t0 > DEADLINE:
        break
    st = p.state()
    if (st.get("screen") or {}).get("kind") != "overworld":
        st, k = bot.settle(verbose=True, max_steps=200); log("settle:", k)
        continue
    st, ok, last = bot.walk(TARGET, verbose=False, max_loops=3)
    log("walk", TARGET, ok, json.dumps(st.get("position")), (st.get("screen") or {}).get("kind"))
    if ok:
        break
    if (st.get("screen") or {}).get("kind") != "overworld":
        st, k = bot.settle(verbose=True, max_steps=200); log("settle:", k)

st = p.state()
log("END pos:", json.dumps(st.get("position")), "kind:", (st.get("screen") or {}).get("kind"))
log("team:", [(m.get("name"), m.get("level"), m.get("hp")) for m in (st.get("team") or []) if isinstance(m, dict)], "money:", st.get("money"))
log("people:", json.dumps(st.get("people"))[:600])
log("exits:", json.dumps(st.get("exits"))[:600])
