#!/usr/bin/env python3
"""Background farm: switch-train GEODUDE / BELLSPROUT / TOGEPI to Lv 30 at Route 45 grass
(next to Blackthorn Pokemon Center). Heals and saves automatically. Logs progress to stdout."""
import json
import sys
import time

sys.path.insert(0, "tools")
import bot
import playlib as p

TARGET_LEVEL = 30
GRASS = (647, 212)
START = time.time()
DEADLINE = float(sys.argv[1]) if len(sys.argv) > 1 else 6 * 3600


def log(*a):
    print("%7.0fs" % (time.time() - START), *a, flush=True)


def team(st):
    return {m.get("name"): m for m in (st.get("team") or []) if isinstance(m, dict)}


def kind(st):
    return (st.get("screen") or {}).get("kind", "")


def state_full():
    return p.call("get_state", {"detail": "full"})


def to_overworld():
    st = state_full()
    if kind(st) != "overworld":
        bot.settle(verbose=False, max_steps=120)
        st = state_full()
    return st


def go_to(action, label="Walk."):
    for _ in range(4):
        to_overworld()
        try:
            r = p.act(action, label)
        except Exception as e:  # noqa: BLE001 - timeout: check where we ended
            log("  go_to exception", repr(e)[:120])
            continue
        if r.get("ok"):
            return True
        err = r.get("error") or {}
        if err.get("code") != "INTERRUPTED":
            log("  go_to err:", json.dumps(err)[:140])
            return False
    return False


def set_lead(name):
    st = to_overworld()
    lst = [m for m in (st.get("team") or []) if isinstance(m, dict)]
    if lst and str(lst[0].get("name", "")).upper() == name:
        return True
    t = team(st)
    if name not in t or "FERALIGATR" not in t:
        return False
    order = [t[name]["id"], t["FERALIGATR"]["id"]] + [m["id"] for m in lst if m.get("name") not in (name, "FERALIGATR")]
    r = p.act({"type": "reorder_party", "order": order}, f"Put {name} first for EXP.")
    return bool(r.get("ok"))


def back_to_grass():
    # one go_to: warps out of the Center, runs through the city and the grass
    return go_to({"type": "go_to", "x": GRASS[0], "y": GRASS[1], "map": "Route 45",
                  "run_in_encounter_areas": True}, "Run back to the grass.")
    # (the map name lets go_to use the Center warps by itself)


def heal_trip():
    log("HEAL TRIP start")
    set_lead("FERALIGATR")
    go_to({"type": "go_to", "target": "exit:north"}, "Go north to Blackthorn City.")
    go_to({"type": "go_to", "target": "warp:6"}, "Enter the Pokemon Center.")
    st = to_overworld()
    log("  at:", (st.get("position") or {}).get("map"))
    r = p.act({"type": "heal"}, "Heal the team.")
    log("  heal:", r.get("ok"))
    st = to_overworld()
    r = p.act({"type": "save_game"}, "Save the game.")
    log("  saved:", r.get("ok"))
    st = to_overworld()
    team_now = team(st)
    log("  team:", [(n, team_now[n].get("level"), team_now[n].get("hp")) for n in team_now])


def encounter():
    set_lead(trainee)
    p.act({"type": "find_encounter"}, "Find a wild Pokemon.")
    st = state_full()
    if kind(st) != "battle_command":
        to_overworld()
        return
    me, foes = bot.battle_info(st)
    if not me or not foes:
        to_overworld()
        return
    if str(me.get("name", "")).upper() == trainee:
        f = team(st).get("FERALIGATR")
        hp = str((f or {}).get("hp", "0/1"))
        if f and not hp.startswith("0/"):
            p.act({"type": "switch", "pokemon": f["id"]}, "Switch Feraligatr in for the KO.")
            st = state_full()
            if kind(st) == "battle_command":
                bot.battle_loop(verbose=False)
            to_overworld()
            return
    if kind(state_full()) == "battle_command":
        bot.battle_loop(verbose=False)
    to_overworld()


# --- main ---
st = to_overworld()
log("START", json.dumps(st.get("position"))[:120], kind(st))
t = team(st)
log("team:", [(n, t[n].get("level"), t[n].get("hp")) for n in t])

backup_ids = [m["id"] for m in (st.get("team") or []) if isinstance(m, dict) and m.get("name") != "FERALIGATR"]
log("backup ids:", backup_ids)
trainee = None
battles = 0
last_report = 0
fails = 0
while time.time() - START < DEADLINE:
    try:
        st = to_overworld()
        if kind(st) != "overworld":
            log("STUCK on", kind(st), json.dumps(st.get("screen"))[:200])
            fails += 1
            time.sleep(2)
            if fails > 10:
                break
            continue
        lst = [m for m in (st.get("team") or []) if isinstance(m, dict)]
        byid = {m["id"]: m for m in lst}
        if not any(m.get("name") == "FERALIGATR" for m in lst) or not all(i in byid for i in backup_ids):
            log("team read empty/odd:", json.dumps(st.get("team"))[:200])
            fails += 1
            time.sleep(2)
            if fails > 10:
                break
            continue
        fails = 0
        cands = sorted([(byid[i]["level"], i) for i in backup_ids if byid[i]["level"] < TARGET_LEVEL])
        if not cands:
            log("ALL TARGETS REACHED")
            break
        trainee = byid[cands[0][1]]["name"]
        f = next(m for m in lst if m.get("name") == "FERALIGATR")
        fcur, fmx = p.hp(f)
        trcur, trmx = p.hp(byid[cands[0][1]])
        m = str((st.get("position") or {}).get("map") or "")
        if "Route 45" not in m:
            set_lead("FERALIGATR")
            if not back_to_grass():
                log("could not get back to grass; retry")
                time.sleep(1)
            continue
        if fcur < 45 or trcur < 12:
            heal_trip()
            continue
        encounter()
        battles += 1
        if battles % 10 == 0 or time.time() - last_report > 120:
            last_report = time.time()
            st = state_full()
            t = team(st)
            log("battles", battles, "|", [(n, t[n].get("level"), t[n].get("hp")) for n in t])
    except Exception as e:  # noqa: BLE001 - keep farming after transient errors
        log("EXC", repr(e)[:200])
        fails += 1
        time.sleep(1)
        if fails > 20:
            break

st = state_full()
t = team(st)
log("END", [(n, t[n].get("level"), t[n].get("hp")) for n in t], "battles", battles, "kind", kind(st))
