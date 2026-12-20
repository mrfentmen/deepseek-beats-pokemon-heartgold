import sys, json, time, os
sys.path.insert(0, "tools"); sys.path.insert(0, "/tmp")
import playlib as p, bot, candy2

START = time.time()
MAX_SECONDS = 3 * 3600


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


def team_summary(st):
    return [(m.get("name"), m.get("level"), m.get("hp")) for m in (st.get("team") or []) if isinstance(m, dict)]


def lead_pp(st):
    t = st.get("team") or []
    if not t:
        return 0
    tot = 0
    for s in (t[0].get("moves") or []):
        try:
            tot += int(str(s).rsplit(" ", 1)[-1].split("/")[0])
        except Exception:
            pass
    return tot


def heal_trip():
    log("HEAL TRIP start | team:", team_summary(state()))
    ok = go({"target": "Cerulean City", "accept_one_way": True}, tries=12)
    log("  to city:", ok, (state().get("position") or {}).get("map"))
    go({"x": 1309, "y": 132}, tries=8)
    go({"target": "warp:3"}, tries=8)
    st = state()
    if "Pokecenter" in str((st.get("position") or {}).get("map")):
        r = p.act({"type": "heal"}, "Heal team.")
        log("  heal:", r.get("ok"), str(r.get("detail"))[:60])
        to_overworld()
        to_overworld()
        p.act({"type": "save_game"}, "Save after heal.")
        log("  saved after heal")
        # back into the cave
        go({"target": "warp:0"}, tries=6)
        ok = go({"target": "Cerulean Cave 1F", "accept_one_way": True}, tries=14)
        log("  back to cave:", ok, (state().get("position") or {}).get("map"))
    else:
        log("  NOT in pokecenter:", st.get("position"))


def main():
    st = to_overworld()
    log("START", (st.get("position") or {}).get("map"), (st.get("position") or {}).get("x"), (st.get("position") or {}).get("y"),
        "| team:", team_summary(st), "| money:", st.get("money"))
    battles = 0
    since_heal = 0
    while time.time() - START < MAX_SECONDS and not os.path.exists("/tmp/grind_stop"):
        st = to_overworld()
        if kind(st) != "overworld":
            log("STUCK on", kind(st), json.dumps(st.get("screen"))[:150])
            time.sleep(2)
            continue
        # heal conditions
        t0 = (st.get("team") or [{}])[0]
        try:
            hc, hm = [int(x) for x in str(t0.get("hp", "0/1")).split("/")]
        except Exception:
            hc, hm = 1, 1
        low_hp = hc * 100 < hm * 60
        if since_heal >= 40 or lead_pp(st) <= 3 or low_hp:
            log("  heal reason: since_heal=%d pp=%d hp=%d/%d" % (since_heal, lead_pp(st), hc, hm))
            heal_trip()
            since_heal = 0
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
        since_heal += 1
        st = state()
        log("battle#%d" % battles, foe.get("name"), foe.get("level"), "| team:", team_summary(st), "| pp", lead_pp(st), "| money", st.get("money"))
        if battles % 5 == 0:
            p.act({"type": "save_game"}, "Save.")
            log("  saved")


if __name__ == "__main__":
    main()
