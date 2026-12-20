"""Wild EXP grind in Cerulean Cave 1F with lead rotation toward the user's level targets.

Usage: python3 -u /tmp/grind_rot.py [max_seconds]
Stops on: time limit, /tmp/grind_stop file, or all targets reached. Saves every 5 battles.
"""
import sys, json, time, os
sys.path.insert(0, "tools"); sys.path.insert(0, "/tmp")
import playlib as p, bot, candy2

TARGETS = [("FERALIGATR", 95), ("MEWTWO", 90), ("LUGIA", 80), ("GRAVELER", 82)]
MAXSEC = float(sys.argv[1]) if len(sys.argv) > 1 else 1800.0
STOPFILE = "/tmp/grind_stop"
HEAL_AT = 40
START = time.time()


def log(*a):
    print("%6.0fs" % (time.time() - START), *a, flush=True)


def state():
    return p.call("get_state", {"detail": "full"})


def kind(st):
    return (st.get("screen") or {}).get("kind", "")


def to_overworld():
    st = state()
    if kind(st) != "overworld":
        st = candy2.settle()
        st = state()
    return st


def go(payload, tries=8):
    for i in range(tries):
        to_overworld()
        r = p.act(dict({"type": "go_to"}, **payload), "Go.")
        if r.get("ok"):
            return True
        if (r.get("error") or {}).get("code") != "INTERRUPTED":
            log("  go err", str(r.get("detail") or r.get("error"))[:120])
            return False
    return False


def team(st):
    return [(m.get("name"), m.get("level"), m.get("hp")) for m in (st.get("team") or []) if isinstance(m, dict)]


def lead_hp(st):
    t0 = (st.get("team") or [{}])[0]
    try:
        hc, hm = [int(x) for x in str(t0.get("hp", "0/1")).split("/")]
    except Exception:
        hc, hm = 1, 1
    return hc, hm


def lead_pp(st):
    t = st.get("team") or []
    tot = 0
    if t:
        for s in (t[0].get("moves") or []):
            try:
                tot += int(str(s).rsplit(" ", 1)[-1].split("/")[0])
            except Exception:
                pass
    return tot


def deficits(st):
    by = {m.get("name"): m for m in (st.get("team") or []) if isinstance(m, dict)}
    out = []
    for nm, tgt in TARGETS:
        m = by.get(nm)
        if m and int(m.get("level") or 0) < tgt:
            out.append((tgt - int(m["level"]), nm, int(m["level"]), tgt))
    return out


def pick_lead(st):
    d = deficits(st)
    if not d:
        return None
    d.sort(key=lambda x: (-x[0], x[2]))
    return d[0][1]


def make_lead(st, name):
    lst = [m for m in (st.get("team") or []) if isinstance(m, dict)]
    if lst and str(lst[0].get("name", "")).upper() == name:
        return True
    m0 = next((m for m in lst if m.get("name") == name), None)
    if not m0:
        return False
    order = [m0["id"]] + [m["id"] for m in lst if m["id"] != m0["id"]]
    r = p.act({"type": "reorder_party", "order": order}, "Lead with %s." % name)
    log("  lead ->", name, r.get("ok"), str(r.get("detail") or r.get("error"))[:80])
    return bool(r.get("ok"))


def heal_trip():
    log("HEAL TRIP | team:", team(state()))
    go({"target": "Cerulean City", "accept_one_way": True}, tries=12)
    go({"x": 1309, "y": 132}, tries=8)
    go({"target": "warp:3"}, tries=8)
    st = state()
    if "Pokecenter" in str((st.get("position") or {}).get("map")):
        r = p.act({"type": "heal"}, "Heal team.")
        log("  heal:", r.get("ok"), str(r.get("detail"))[:60])
        to_overworld(); to_overworld()
        p.act({"type": "save_game"}, "Save after heal.")
        log("  saved after heal")
        nxt = pick_lead(state())
        if nxt:
            make_lead(state(), nxt)
        go({"target": "warp:0"}, tries=6)
        ok = go({"target": "Cerulean Cave 1F", "accept_one_way": True}, tries=14)
        log("  back to cave:", ok, (state().get("position") or {}).get("map"))
    else:
        log("  NOT in pokecenter:", st.get("position"))


def main():
    st = to_overworld()
    log("START", (st.get("position") or {}).get("map"), "| team:", team(st), "| money:", st.get("money"))
    if "Cerulean Cave" not in str((st.get("position") or {}).get("map")):
        go({"target": "Cerulean Cave 1F", "accept_one_way": True}, tries=16)
        st = to_overworld()
        log("at cave:", (st.get("position") or {}).get("map"), (st.get("position") or {}).get("x"), (st.get("position") or {}).get("y"))
    cur = (st.get("team") or [{}])[0].get("name")
    nxt = pick_lead(st)
    if nxt and cur != nxt:
        make_lead(st, nxt)
    battles = 0
    stuck = 0
    while time.time() - START < MAXSEC and not os.path.exists(STOPFILE):
        st = to_overworld()
        if not deficits(st):
            log("DONE: all targets reached", team(st))
            break
        if kind(st) != "overworld":
            stuck += 1
            log("STUCK on", kind(st), json.dumps(st.get("screen"))[:150])
            if stuck >= 5:
                break
            time.sleep(1)
            continue
        stuck = 0
        hc, hm = lead_hp(st)
        pp = lead_pp(st)
        if hc <= 0 or hc * 100 < hm * 60 or pp <= 3 or battles >= HEAL_AT:
            log("  heal reason: battles=%d pp=%d hp=%d/%d" % (battles, pp, hc, hm))
            heal_trip()
            battles = 0
            continue
        r = p.act({"type": "find_encounter"}, "Find a wild Pokemon.")
        st = state()
        if kind(st) != "battle_command":
            if not r.get("ok"):
                log("  find_encounter:", str(r.get("detail") or r.get("error"))[:120])
            continue
        me, foes = bot.battle_info(st)
        foe = foes[0] if foes else {}
        try:
            st = bot.battle_loop(verbose=False, max_turns=15)
            st = candy2.settle()
        except Exception as e:
            log("  battle err", repr(e)[:120])
            continue
        battles += 1
        st = state()
        log("battle#%d" % battles, foe.get("name"), foe.get("level"), "| team:", team(st), "| pp", lead_pp(st))
        if battles % 5 == 0:
            p.act({"type": "save_game"}, "Save.")
            log("  saved")
    st = state()
    log("END battles=%d | team:" % battles, team(st))
    if kind(st) != "overworld":
        try:
            st = candy2.settle()
        except Exception:
            pass
    p.act({"type": "save_game"}, "Save at stop.")
    log("final save done | screen:", kind(state()))


if __name__ == "__main__":
    main()
