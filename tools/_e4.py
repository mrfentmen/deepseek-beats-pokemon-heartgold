#!/usr/bin/env python3
"""Drive one Elite Four battle: best move, switch to a better teammate when the matchup
is bad or HP is low, pick the best replacement after a faint, use a Full Heal on sleep."""
import json
import sys
import time

sys.path.insert(0, "tools")
import bot
import playlib as p

FULL_HEAL = "item:27"

MOVE_INFO = {
    "Surf": ("Water", 95), "Waterfall": ("Water", 80), "Whirlpool": ("Water", 15), "Ice Fang": ("Ice", 65),
    "Tackle": ("Normal", 40), "Rock Throw": ("Rock", 50), "Strength": ("Normal", 80),
    "Vine Whip": ("Grass", 35), "Cut": ("Normal", 50), "Wrap": ("Normal", 15),
    "Fly": ("Flying", 90), "Extrasensory": ("Psychic", 80),
    "Fire Blast": ("Fire", 120), "Sacred Fire": ("Fire", 100),
}


def parse_any(mon):
    """Moves from a full-state mon: detailed (battle) or short ("Vine Whip 15/15") form."""
    out = []
    for s in (mon.get("moves") or []):
        m = bot.MOVE_RE.match(str(s))
        if m:
            mid, name, typ, cat, power, acc, pp, maxpp = m.groups()
            out.append({"id": mid, "name": name, "type": typ, "power": int(power or 0),
                        "acc": int(acc or 100), "pp": int(pp)})
            continue
        try:
            nm, rest = str(s).rsplit(" ", 1)
            pp = int(rest.split("/")[0])
        except Exception:
            continue
        info = MOVE_INFO.get(nm)
        if not info:
            continue
        out.append({"id": None, "name": nm, "type": info[0], "power": info[1], "acc": 100, "pp": pp})
    return out


def pick(mon, foe):
    """Best damaging move for mon vs foe: (move, score, eff)."""
    my_types = bot.split_types(mon.get("types"))
    ft = bot.split_types(foe.get("types"))
    best, best_sc, best_e = None, 0.0, 0.0
    for mv in parse_any(mon):
        if mv["pp"] <= 0 or mv["power"] <= 0:
            continue
        e = bot.eff(mv["type"], ft)
        if e <= 0:
            continue
        sc = mv["power"] * e * (1.3 if mv["type"] in my_types else 1.0) * mv["acc"] / 100.0
        if sc > best_sc + 1e-9 or (abs(sc - best_sc) <= 1e-9 and e > best_e):
            best, best_sc, best_e = mv, sc, e
    return best, best_sc, best_e



def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def sf():
    return p.call("get_state", {"detail": "full"})


def frac(mon):
    cur, mx = p.hp(mon)
    return cur / max(mx, 1)


def alive(mon):
    return p.hp(mon)[0] > 0


def best_move(mon, foe):
    mv, sc = bot.choose_move(mon, foe)
    if mv is None:
        return None, 0, 0.0
    e = bot.eff(mv["type"], bot.split_types(foe.get("types")))
    return mv, sc, e


def item_id(st, label):
    for pocket, txt in (st.get("bag") or {}).items():
        for part in str(txt).split(","):
            part = part.strip()
            if label.lower() in part.lower():
                return part.split()[0]
    return None


st = sf()
turns = 0
asleep_id = None
while turns < 120:
    k = (st.get("screen") or {}).get("kind", "")
    sc = st.get("screen") or {}
    if k == "overworld":
        break
    if k == "battle_command":
        me, foes = bot.battle_info(st)
        if not me or not foes:
            break
        foe = foes[0]
        # Full Heal if asleep or status (paralysis, poison, burn...)
        cur_status = {m["id"]: m for m in (st.get("team") or []) if isinstance(m, dict)}.get(me.get("id"), {}).get("status")
        if (asleep_id and me.get("id") == asleep_id) or cur_status:
            fh = item_id(st, "Full Heal")
            if not fh and cur_status and "poison" in cur_status:
                fh = item_id(st, "Pecha Berry")
                if fh:
                    log("TURN", me.get("name"), me.get("hp"), "| STATUS", cur_status, "-> use Pecha Berry")
            if fh:
                log("TURN", me.get("name"), me.get("hp"), "| STATUS", cur_status or "asleep", "-> use", "Pecha Berry" if fh == item_id(st, "Pecha Berry") else "Full Heal")
                r = p.act({"type": "use_item", "item": fh, "target": me.get("id")}, "Use a Full Heal.")
                for m in (r.get("messages_since_last_call") or [])[-4:]:
                    log("   ", str(m)[:130])
                asleep_id = None
                st = sf()
                turns += 1
                continue
        mv, scv, e = pick(me, foe)
        tf = frac(me)
        others = []
        for m in (st.get("team") or []):
            if isinstance(m, dict) and m.get("id") != me.get("id") and alive(m):
                mv2, sc2, e2 = pick(m, foe)
                others.append((sc2, m, mv2, e2))
        others.sort(key=lambda x: -x[0])
        if mv is None:
            if others and others[0][2] is not None:
                sc2, m2, mv2, e2 = others[0]
                log("TURN", me.get("name"), me.get("hp"), "vs", foe.get("name"), foe.get("hp"),
                    "| NO MOVE -> SWITCH ->", m2.get("name"), "(next move:", mv2["name"], "eff", e2, ")")
                r = p.act({"type": "switch", "pokemon": m2["id"]}, "Switch to %s." % m2.get("name"))
                log("   ", r.get("ok"), json.dumps(r.get("error"))[:100])
                st = sf()
                turns += 1
                continue
            anym = [x for x in parse_any(me) if x["pp"] > 0 and x.get("id")]
            if not anym:
                log("NO MOVE and NO PP - stopping")
                break
            mv = anym[0]
        do_switch = False
        if others:
            sc2, m2, mv2, e2 = others[0]
            if (e <= 0.5 or tf < 0.3) and sc2 > scv * 1.25 and frac(m2) > 0.35 and tf < 0.7:
                risky = any(bot.eff(ft, bot.split_types(m2.get("types"))) >= 2.0 for ft in bot.split_types(foe.get("types")))
                if risky:
                    log("   (skip switch to", m2.get("name"), "- weak to foe type)")
                else:
                    do_switch = True
        if do_switch:
            log("TURN", me.get("name"), me.get("hp"), "vs", foe.get("name"), foe.get("hp"),
                "| SWITCH ->", m2.get("name"), "(next move:", mv2["name"] if mv2 else None, "eff", e2, ")")
            r = p.act({"type": "switch", "pokemon": m2["id"]}, "Switch to %s." % m2.get("name"))
            log("   ", r.get("ok"), json.dumps(r.get("error"))[:100])
            st = sf()
            turns += 1
            continue
        log("TURN", me.get("name"), me.get("hp"), "vs", foe.get("name"), foe.get("hp"),
            "| use", mv["name"], "(eff", e, ")")
        r = p.act({"type": "attack", "move": mv["id"]}, "%s uses %s." % (me.get("name"), mv["name"]))
        for m in (r.get("messages_since_last_call") or [])[-5:]:
            log("   ", str(m)[:130])
            if "asleep" in str(m).lower() and "fell asleep" in str(m).lower():
                asleep_id = me.get("id")
            if "woke up" in str(m).lower():
                asleep_id = None
        st = sf()
        turns += 1
        continue
    if k.startswith("party:"):
        entries = [e for e in (sc.get("entries") or []) if str(e.get("id", "")).startswith("mon:") and e.get("selectable", True) is not False]
        b = st.get("battle") or {}
        foes = [x for x in (b.get("battlers") or []) if str(x.get("position", "")).startswith("foe")]
        team = {m["id"]: m for m in (st.get("team") or []) if isinstance(m, dict)}
        chosen = None
        if foes and entries:
            scored = []
            for e in entries:
                m = team.get(e["id"])
                if m:
                    mv, sc2, e2 = pick(m, foes[0])
                    if any(bot.eff(ft, bot.split_types(m.get("types"))) >= 2.0 for ft in bot.split_types(foes[0].get("types"))):
                        sc2 *= 0.3
                    scored.append((sc2, e["id"], m.get("name")))
            scored.sort(reverse=True)
            if scored:
                chosen = scored[0][1]
                log("PARTY: send", scored[0][2], "(score", scored[0][0], ")")
        if chosen is None and entries:
            chosen = entries[0]["id"]
        r = p.act({"type": "choose", "entry": chosen}, "Send the next Pokemon.")
        st = sf()
        continue
    # other prompts: dialogues, yes/no, level-up screens... one step at a time
    bot.settle(verbose=True, max_steps=1)
    st = sf()
    continue

st = sf()
log("END kind:", (st.get("screen") or {}).get("kind"), "pos:", json.dumps(st.get("position"))[:80])
log("team:", [(m.get("name"), m.get("level"), m.get("hp")) for m in (st.get("team") or []) if isinstance(m, dict)])
