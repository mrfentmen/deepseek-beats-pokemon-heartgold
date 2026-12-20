import sys, json, time, re
sys.path.insert(0, "tools"); sys.path.insert(0, "/tmp")
import playlib as p, bot, candy2

name = sys.argv[1] if len(sys.argv) > 1 else "next"
t0 = time.time()


def log(*a):
    print("%.0fs" % (time.time() - t0), *a, flush=True)


def state():
    return p.call("get_state", {"detail": "full"})


def kind(st):
    return (st.get("screen") or {}).get("kind")


def go(payload, tries=6):
    for i in range(tries):
        candy2.settle()
        r = p.act(dict({"type": "go_to"}, **payload), "Go.")
        if r.get("ok"):
            return True, r
        err = str(r.get("detail") or r.get("error"))
        if "blocked" in err.lower():
            m = re.search(r"person:(\d+)", err)
            if m:
                pid = "person:" + m.group(1)
                log("  blocked; interacting", pid)
                rr = p.act({"type": "interact", "target": pid}, "Talk.")
                log("  interact:", rr.get("ok"), str(rr.get("detail") or rr.get("error"))[:80])
                candy2.settle()
                continue
        log("  go:", err[:140])
    return False, None


def find_target(st):
    for line in (st.get("people") or []) + (st.get("people_off_screen") or []):
        s = line if isinstance(line, str) else json.dumps(line)
        if name.lower() in s.lower() and "trainer" in s.lower():
            m = re.search(r"(person:\d+).*? at (\d+),(\d+)", s)
            if m:
                return (m.group(1), int(m.group(2)), int(m.group(3)), s)
    return None


st = state()
log("start", (st.get("position") or {}).get("map"), (st.get("position") or {}).get("x"), (st.get("position") or {}).get("y"),
    "| team:", [(m.get("name"), m.get("level"), m.get("hp")) for m in (st.get("team") or []) if isinstance(m, dict)])

target = find_target(st)
for i in range(6):
    if target:
        break
    ok, _ = go({"target": "warp:1"})
    log("warp1 ->", ok, (state().get("position") or {}).get("map"))
    st = state()
    if kind(st) != "overworld":
        st = candy2.settle()
        st = state()
    target = find_target(st)

if not target:
    log("TARGET NOT FOUND. people:", json.dumps(st.get("people"))[:300], "| off:", json.dumps(st.get("people_off_screen"))[:300])
    sys.exit(1)
pid, tx, ty, sline = target
log("target:", sline[:120])

adj = None
for (ax, ay) in [(tx, ty + 1), (tx, ty - 1), (tx - 1, ty), (tx + 1, ty)]:
    ok, r = go({"x": ax, "y": ay})
    if ok:
        pos = state().get("position") or {}
        if (pos.get("x"), pos.get("y")) == (ax, ay):
            adj = (ax, ay)
            break
log("adjacent:", adj)
if not adj:
    log("could not reach adjacent tile")
    sys.exit(1)

r = p.act({"type": "interact", "target": pid}, "Talk to the trainer.")
log("interact:", r.get("ok"), str(r.get("detail") or r.get("error"))[:100])
candy2.settle()

while time.time() - t0 < 440:
    st = state()
    k = kind(st)
    log("screen=%s" % k)
    if k == "overworld":
        break
    if k == "battle_command":
        st = bot.battle_loop(verbose=True, max_turns=80)
    else:
        st = candy2.settle()

st = state()
log("FINAL screen:", kind(st), "| pos:", st.get("position"))
log("team:", [(m.get("name"), m.get("level"), m.get("hp")) for m in (st.get("team") or []) if isinstance(m, dict)])
log("money:", st.get("money"))
r = p.act({"type": "save_game"}, "Save.")
log("save:", r.get("ok"))
