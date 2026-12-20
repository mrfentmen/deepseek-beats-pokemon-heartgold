#!/usr/bin/env python3
"""Farm wild battles in Victory Road 3F.
The lowest trainee leads and fights alone (full exp) while the next trainee holds the Exp Share;
if the matchup or HP is bad the trainee switches to FERALIGATR, who finishes the battle.
Heals at the Pokemon League nurse (3F door -> Indigo Plateau -> League entrance) and saves there.
Args: target_level [deadline_seconds]"""
import json
import sys
import time

sys.path.insert(0, "tools")
import bot
import playlib as p

TARGET = int(sys.argv[1]) if len(sys.argv) > 1 else 45
DEADLINE = float(sys.argv[2]) if len(sys.argv) > 2 else 6 * 3600
START = time.time()
TRAINEES = ("WEEPINBELL", "GRAVELER", "TOGETIC")
EXP_SHARE = "item:216"
SOLO_SCORE = 140


def log(*a):
    print("%7.0fs" % (time.time() - START), *a, flush=True)


def sf():
    return p.call("get_state", {"detail": "full"})


def kind(st):
    return (st.get("screen") or {}).get("kind", "")


def team(st):
    return {m.get("name"): m for m in (st.get("team") or []) if isinstance(m, dict)}


def mapname(st):
    return str((st.get("position") or {}).get("map") or "")


def pp_total(mon):
    total = 0
    for mv in (mon.get("moves") or []):
        try:
            total += int(str(mv).rsplit(" ", 1)[1].split("/")[0])
        except Exception:  # noqa: BLE001
            pass
    return total


def to_overworld():
    st = sf()
    if kind(st) != "overworld":
        bot.settle(verbose=False, max_steps=120)
        st = sf()
    return st


def go(target, label="Walk."):
    for _ in range(4):
        st = to_overworld()
        if kind(st) != "overworld":
            continue
        r = p.act({"type": "go_to", "target": target}, label)
        if r.get("ok"):
            return True
        err = r.get("error") or {}
        if err.get("code") != "INTERRUPTED":
            log("  go_to err", target, json.dumps(err)[:140])
            return False
    return False


def set_lead(name):
    st = to_overworld()
    lst = [m for m in (st.get("team") or []) if isinstance(m, dict)]
    if lst and str(lst[0].get("name", "")).upper() == name:
        return True
    t = team(st)
    if name not in t:
        return False
    order = [t[name]["id"]] + [m["id"] for m in lst if m.get("name") != name]
    r = p.act({"type": "reorder_party", "order": order}, "Put %s first." % name)
    return bool(r.get("ok"))


def exp_share_to(target_id):
    st = sf()
    holder = None
    for m in (st.get("team") or []):
        if isinstance(m, dict) and m.get("held_item"):
            holder = m
            break
    if holder and holder.get("id") == target_id:
        return
    if holder:
        p.act({"type": "take_item", "pokemon": holder["id"]}, "Take the Exp. Share.")
    p.act({"type": "give_item", "item": EXP_SHARE, "pokemon": target_id},
          "Give the Exp. Share to the trainee.")
    log("  exp share ->", target_id)


def league_trip():
    """Heal at the League nurse, save, come back to Victory Road 3F."""
    st = to_overworld()
    if "League Entrance" not in mapname(st):
        if "Indigo Plateau" not in mapname(st):
            go("warp:5", "Enter the Indigo Plateau door.")
            st = to_overworld()
        if "Indigo Plateau" in mapname(st):
            go("warp:1", "Enter the Pokemon League building.")
            st = to_overworld()
    if "League Entrance" in mapname(st):
        r = p.act({"type": "heal"}, "Heal the team at the nurse.")
        log("  heal:", r.get("ok"))
        p.act({"type": "save_game"}, "Save the game.")
        go("warp:0", "Leave the League building.")
        st = to_overworld()
        if "Indigo Plateau" in mapname(st):
            go("warp:0", "Enter Victory Road.")
            st = to_overworld()
    log("  trip done at", mapname(st), (st.get("position") or {}).get("x"), (st.get("position") or {}).get("y"))


def battle(lead_name):
    """Trainee leads; steps aside for FERALIGATR when the move or HP is bad."""
    st = sf()
    for _ in range(80):
        if kind(st) != "battle_command":
            break
        me, foes = bot.battle_info(st)
        if not me or not foes:
            break
        if str(me.get("name", "")).upper() == lead_name:
            cur, mx = p.hp(me)
            frac = cur / max(mx, 1)
            mv, sc, tgt = bot.pick_attack(me, foes)
            if frac <= 0.35 or not mv or sc < SOLO_SCORE:
                f = team(st).get("FERALIGATR")
                if f and not str(f.get("hp", "0/1")).startswith("0/"):
                    p.act({"type": "switch", "pokemon": f["id"]}, "Feraligatr steps in.")
                    st = sf()
                    continue
            if not mv:
                p.act({"type": "run"}, "Run.")
                st = sf()
                break
            p.act({"type": "attack", "move": mv["id"]}, "%s uses %s." % (lead_name, mv["name"]))
            st = sf()
            continue
        st = bot.battle_loop(verbose=False, use_potion_at=0.22)
        st = sf()
        break
    bot.settle(verbose=False, max_steps=80)


st = to_overworld()
log("START", mapname(st), (st.get("position") or {}).get("x"), (st.get("position") or {}).get("y"), kind(st))
t = team(st)
log("team:", [(n, t[n].get("level"), t[n].get("hp")) for n in t])
battles = 0
fails = 0
last_report = 0
while time.time() - START < DEADLINE:
    try:
        st = to_overworld()
        if kind(st) != "overworld":
            log("STUCK", kind(st), json.dumps(st.get("screen"))[:160])
            fails += 1
            time.sleep(2)
            if fails > 10:
                break
            continue
        t = team(st)
        lst = [m for m in (st.get("team") or []) if isinstance(m, dict)]
        if "FERALIGATR" not in t or len(lst) < 3:
            log("team read odd:", json.dumps(st.get("team"))[:200])
            fails += 1
            time.sleep(2)
            if fails > 10:
                break
            continue
        fails = 0
        cands = sorted([t[n] for n in TRAINEES if n in t and int(t[n].get("level", 0)) < TARGET],
                       key=lambda m: int(m.get("level", 0)))
        if not cands:
            log("ALL TARGETS REACHED", [(n, t[n].get("level")) for n in t])
            break
        lead = cands[0]
        share = cands[1] if len(cands) > 1 else cands[0]
        f = t["FERALIGATR"]
        fcur, fmx = p.hp(f)
        lcur, lmx = p.hp(lead)
        if (fcur <= 0.45 * fmx or lcur <= 0.35 * lmx or pp_total(f) <= 2
                or "Victory Road" not in mapname(st)):
            league_trip()
            continue
        set_lead(lead["name"])
        exp_share_to(share["id"])
        r = p.act({"type": "find_encounter"}, "Find a wild Pokemon.")
        if not r.get("ok"):
            log("find_encounter err", json.dumps(r.get("error"))[:140])
            if "INVALID" in json.dumps(r.get("error"))[:60] or "NOT_AVAILABLE" in json.dumps(r.get("error"))[:60]:
                league_trip()
            time.sleep(1)
            continue
        battle(lead["name"])
        battles += 1
        if battles % 5 == 0 or time.time() - last_report > 180:
            last_report = time.time()
            st = sf()
            t = team(st)
            log("battles", battles, "lead", lead["name"], "|",
                [(n, t[n].get("level"), t[n].get("hp")) for n in t])
    except Exception as e:  # noqa: BLE001
        log("EXC", repr(e)[:200])
        fails += 1
        time.sleep(1)
        if fails > 20:
            break

st = sf()
t = team(st)
log("END", [(n, t[n].get("level"), t[n].get("hp")) for n in t], "battles", battles)
