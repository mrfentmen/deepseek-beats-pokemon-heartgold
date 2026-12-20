#!/usr/bin/env python3
"""Solo farm at Route 45 grass: the trainee fights alone (full EXP) when the matchup is good;
Feraligatr steps in only when the trainee is weak or the foe resists its moves.
Args: target_level [deadline_seconds]"""
import json
import sys
import time

sys.path.insert(0, "tools")
import bot
import playlib as p

TARGET_LEVEL = int(sys.argv[1]) if len(sys.argv) > 1 else 30
DEADLINE = float(sys.argv[2]) if len(sys.argv) > 2 else 6 * 3600
GRASS = (647, 212)
SOLO_SCORE = 150  # choose_move score needed to fight alone
START = time.time()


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
        except Exception as e:  # noqa: BLE001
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
    r = p.act({"type": "reorder_party", "order": order}, f"Put {name} first.")
    return bool(r.get("ok"))


def back_to_grass():
    return go_to({"type": "go_to", "x": GRASS[0], "y": GRASS[1], "map": "Route 45",
                  "run_in_encounter_areas": True}, "Run back to the grass.")


def heal_trip():
    log("HEAL TRIP start")
    set_lead("FERALIGATR")
    go_to({"type": "go_to", "target": "exit:north"}, "Go north to Blackthorn City.")
    go_to({"type": "go_to", "target": "warp:6"}, "Enter the Pokemon Center.")
    st = to_overworld()
    r = p.act({"type": "heal"}, "Heal the team.")
    st = to_overworld()
    r2 = p.act({"type": "save_game"}, "Save the game.")
    st = to_overworld()
    t = team(st)
    log("  healed:", r.get("ok"), "saved:", r2.get("ok"), "|",
        [(n, t[n].get("level"), t[n].get("hp")) for n in t])


def ensure_exp_share(target_id):
    """Put the Exp. Share on target_id (the lowest-level trainee)."""
    st = state_full()
    holder = None
    for m in (st.get("team") or []):
        if isinstance(m, dict) and m.get("held_item"):
            holder = m
            break
    if holder and holder.get("id") == target_id:
        return
    if holder:
        p.act({"type": "take_item", "pokemon": holder["id"]}, "Take the Exp. Share.")
    p.act({"type": "give_item", "item": "item:216", "pokemon": target_id},
          "Give the Exp. Share to the lowest-level Pokemon.")
    log("exp share ->", target_id)


def battle(trainee):
    st = state_full()
    for _ in range(60):
        if kind(st) != "battle_command":
            break
        me, foes = bot.battle_info(st)
        if not me or not foes:
            break
        foe = foes[0]
        if str(me.get("name", "")).upper() == trainee:
            cur, mx = p.hp(me)
            frac = cur / max(mx, 1)
            mv, sc, tgt = bot.pick_attack(me, foes)
            if frac <= 0.35 or not mv or sc < SOLO_SCORE:
                f = team(st).get("FERALIGATR")
                if f and not str(f.get("hp", "0/1")).startswith("0/"):
                    p.act({"type": "switch", "pokemon": f["id"]}, "Feraligatr steps in.")
                    st = state_full()
                    continue
            if not mv:
                p.act({"type": "run"}, "Run.")
                st = state_full()
                break
            p.act({"type": "attack", "move": mv["id"]}, f"{trainee} uses {mv['name']}.")
            st = state_full()
            continue
        # Feraligatr is in: let the standard loop finish the battle
        st = bot.battle_loop(verbose=False)
        st = state_full()
        break
    return to_overworld()


st = to_overworld()
log("START", json.dumps(st.get("position"))[:110], kind(st))
t = team(st)
log("team:", [(n, t[n].get("level"), t[n].get("hp")) for n in t])
_t = {m.get("name"): m.get("id") for m in (st.get("team") or []) if isinstance(m, dict)}
backup_ids = [_t[n] for n in ("WEEPINBELL", "TOGETIC", "GRAVELER") if n in _t]
log("backup priority:", backup_ids)
battles = 0
fails = 0
last_report = 0
trainee = None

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
            log("team read odd:", json.dumps(st.get("team"))[:200])
            fails += 1
            time.sleep(2)
            if fails > 10:
                break
            continue
        fails = 0
        # fixed order: WEEPINBELL (strong solo lane) first; Exp Share goes to the lowest-level one
        cands = [i for i in backup_ids if byid[i]["level"] < TARGET_LEVEL]
        if not cands:
            log("ALL TARGETS REACHED")
            break
        tr_mon = byid[cands[0]]
        trainee = tr_mon["name"]
        f = next(m for m in lst if m.get("name") == "FERALIGATR")
        fcur, fmx = p.hp(f)
        trcur, trmx = p.hp(tr_mon)
        m = str((st.get("position") or {}).get("map") or "")
        if "Route 45" not in m:
            set_lead("FERALIGATR")
            if not back_to_grass():
                log("could not get back to grass; retry")
                time.sleep(1)
            continue
        if trcur <= 0.45 * trmx or fcur < 45:
            heal_trip()
            continue
        others = [i for i in cands if i != cands[0]]
        if others:
            ensure_exp_share(min(others, key=lambda i: byid[i]["level"]))
        set_lead(trainee)
        p.act({"type": "find_encounter"}, "Find a wild Pokemon.")
        battle(trainee)
        battles += 1
        if battles % 5 == 0 or time.time() - last_report > 150:
            last_report = time.time()
            st = state_full()
            t = team(st)
            log("battles", battles, "|", [(n, t[n].get("level"), t[n].get("hp"), t[n].get("exp_to_next_level")) for n in t])
    except Exception as e:  # noqa: BLE001
        log("EXC", repr(e)[:200])
        fails += 1
        time.sleep(1)
        if fails > 20:
            break

st = state_full()
t = team(st)
log("END", [(n, t[n].get("level"), t[n].get("hp")) for n in t], "battles", battles)
