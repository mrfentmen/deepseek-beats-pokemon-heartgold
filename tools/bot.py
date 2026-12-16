"""Play helper for Pokémon HeartGold: settles scenes, walks, and plays battles.

Run from the project folder with tools on sys.path:
    import sys; sys.path.insert(0, "tools")
    import bot
"""
import json
import re
import sys
import time

import playlib as p

# ---------------------------------------------------------------- type chart
CHART = {
    "Normal": {"Rock": .5, "Ghost": 0, "Steel": .5},
    "Fire": {"Fire": .5, "Water": .5, "Grass": 2, "Ice": 2, "Bug": 2, "Rock": .5, "Dragon": .5, "Steel": 2},
    "Water": {"Fire": 2, "Water": .5, "Grass": .5, "Ground": 2, "Rock": 2, "Dragon": .5},
    "Electric": {"Water": 2, "Electric": .5, "Grass": .5, "Ground": 0, "Flying": 2, "Dragon": .5},
    "Grass": {"Fire": .5, "Water": 2, "Grass": .5, "Poison": .5, "Ground": 2, "Flying": .5, "Bug": .5, "Rock": 2, "Dragon": .5, "Steel": .5},
    "Ice": {"Fire": .5, "Water": .5, "Grass": 2, "Ice": .5, "Ground": 2, "Flying": 2, "Dragon": 2, "Steel": .5},
    "Fighting": {"Normal": 2, "Ice": 2, "Poison": .5, "Flying": .5, "Psychic": .5, "Bug": .5, "Rock": 2, "Ghost": 0, "Dark": 2, "Steel": 2},
    "Poison": {"Grass": 2, "Poison": .5, "Ground": .5, "Rock": .5, "Ghost": .5, "Steel": 0},
    "Ground": {"Fire": 2, "Electric": 2, "Grass": .5, "Poison": 2, "Flying": 0, "Bug": .5, "Rock": 2, "Steel": 2},
    "Flying": {"Electric": .5, "Grass": 2, "Fighting": 2, "Bug": 2, "Rock": .5, "Steel": .5},
    "Psychic": {"Fighting": 2, "Poison": 2, "Psychic": .5, "Dark": 0, "Steel": .5},
    "Bug": {"Fire": .5, "Grass": 2, "Fighting": .5, "Poison": .5, "Flying": .5, "Psychic": 2, "Ghost": .5, "Dark": 2, "Steel": .5},
    "Rock": {"Fire": 2, "Ice": 2, "Fighting": .5, "Ground": .5, "Flying": 2, "Bug": 2, "Steel": .5},
    "Ghost": {"Normal": 0, "Psychic": 2, "Ghost": 2, "Dark": .5, "Steel": .5},
    "Dragon": {"Dragon": 2, "Steel": .5},
    "Dark": {"Fighting": .5, "Psychic": 2, "Ghost": 2, "Dark": .5, "Steel": .5},
    "Steel": {"Fire": .5, "Water": .5, "Electric": .5, "Ice": 2, "Rock": 2, "Steel": .5},
}

MOVE_RE = re.compile(
    r"^(move:\d+)\s+(.+?)\s+\((\w+),\s*(\w+)(?:,\s*power\s+(\d+))?(?:,\s*accuracy\s+(\d+)%)?\)\s+(\d+)/(\d+)"
)


def eff(move_type, def_types):
    m = 1.0
    for d in def_types:
        m *= CHART.get(move_type, {}).get(d, 1.0)
    return m


def split_types(t):
    if isinstance(t, list):
        return t
    return [x.strip() for x in str(t or "").replace(",", "/").split("/") if x.strip()]


def parse_moves(mon):
    out = []
    for s in mon.get("moves", []):
        m = MOVE_RE.match(s)
        if not m:
            out.append({"id": s.split()[0], "name": s, "type": "Normal", "cat": "physical", "power": 0, "acc": 100, "pp": 1, "maxpp": 1})
            continue
        mid, name, typ, cat, power, acc, pp, maxpp = m.groups()
        out.append({
            "id": mid, "name": name, "type": typ, "cat": cat,
            "power": int(power or 0), "acc": int(acc or 100),
            "pp": int(pp), "maxpp": int(maxpp),
        })
    return out


def choose_move(me, foe, moves=None):
    moves = moves if moves is not None else parse_moves(me)
    my_types = split_types(me.get("types"))
    foe_types = split_types(foe.get("types"))
    best, best_score = None, -1
    for mv in moves:
        if mv["pp"] <= 0:
            continue
        power = mv["power"]
        if power <= 0:
            # A status move (Leer, Growl...) is only a last resort: never outrank a real attack.
            score = 0.01
        else:
            e = eff(mv["type"], foe_types)
            score = 0.0 if e == 0 else power * e * (1.6 if mv["type"] in my_types else 1.0) * mv["acc"] / 100.0
            # Prefer typed (elemental) attacks over Normal moves like Scratch when both work.
            if mv["type"] != "Normal":
                score *= 1.5
        if score > best_score:
            best, best_score = mv, score
    return best, best_score


def short(st):
    pos = st.get("position") or {}
    sc = st.get("screen") or {}
    team = st.get("team") or []
    if not isinstance(team, list):
        team = []
    t = ", ".join(
        f"{m.get('name')} Lv{m.get('level')} {m.get('hp')}" if isinstance(m, dict) else str(m) for m in team
    )
    return f"{pos.get('map')} ({pos.get('x')},{pos.get('y')}) screen={sc.get('kind')} | {t}"


def find_item_id(st, label):
    """Find an item id in the bag by name label, e.g. 'Potion' -> 'item:17'."""
    bag = st.get("bag") or {}
    for pocket, txt in bag.items():
        for part in str(txt).split(","):
            part = part.strip()
            if label.lower() in part.lower():
                return part.split()[0]
    return None


def _potions_left(st):
    bag = st.get("bag") or {}
    total = 0
    for pocket, txt in bag.items():
        for m in re.finditer(r"Potion x(\d+)", str(txt)):
            total += int(m.group(1))
    return total


# ---------------------------------------------------------------- battle
def battle_info(st):
    b = st.get("battle") or {}
    battlers = b.get("battlers") or []
    # In 2-vs-2 battles the screen says which ally must choose a move ('choosing': 'ally_right').
    choosing = (st.get("screen") or {}).get("choosing")
    me = next((x for x in battlers if choosing and x.get("position") == choosing), None)
    if me is None:
        me = next((x for x in battlers if str(x.get("position", "")).startswith("ally")), None)
    foes = [x for x in battlers if str(x.get("position", "")).startswith("foe")]
    return me, foes


def pick_attack(me, foes, blocked=None):
    """Best (move, score, foe) across all living foes (2-vs-2 battles need a target foe)."""
    blocked = set(blocked or [])
    best = (None, -1, foes[0])
    for f in foes:
        if p.hp(f)[0] <= 0:
            continue
        mv, sc = choose_move(me, f, moves=[m for m in parse_moves(me) if m["id"] not in blocked])
        if mv and sc > best[1]:
            best = (mv, sc, f)
    return best


def battle_loop(max_turns=40, verbose=True, use_potion_at=0.22, allow_catch=None, run_when=None):
    """Play battle_command turns until the battle is over (screen leaves battle_command).
    allow_catch: callable(foe_name, foe_hp_frac, st) -> True to throw a ball (wild only).
    run_when: callable(me, foe) -> True to flee.
    """
    turns = 0
    blocked = []  # moves the game refused this battle (e.g. Disabled)
    while turns < max_turns:
        st = p.state()
        sc = st.get("screen") or {}
        kind = sc.get("kind", "")
        if kind != "battle_command":
            return st
        me, foes = battle_info(st)
        if not me or not foes:
            return st
        # If the ally is fainted, the game asks for another Pokémon (screen kind differs).
        if me.get("hp", "1/1").startswith("0/"):
            return p.act({"type": "switch", "pokemon": me.get("id")}, "Send the next Pokémon.") and p.state()
        foe = foes[0]
        cur, mx = p.hp(me)
        fcur, fmx = p.hp(foe)
        frac = cur / max(mx, 1)
        ffrac = fcur / max(fmx, 1)
        wild = (st.get("battle") or {}).get("kind") == "wild"

        if verbose:
            print(f"    [{kind}] {me.get('name')} {me.get('hp')} vs {foe.get('name')} {foe.get('hp')} (turn {turns+1})")

        # Run if asked
        if wild and run_when and run_when(me, foe):
            r = p.act({"type": "run"}, f"Run from the wild {foe.get('name')}.")
            turns += 1
            continue

        # Catch attempt: weaken to half HP (or lower) first, then throw. Never throw at full HP.
        if wild and allow_catch and allow_catch(foe, ffrac, st):
            ball = find_item_id(st, "Ball")
            if ball and ffrac <= 0.22:
                r = p.act({"type": "throw_ball", "ball": ball}, f"Throw a ball at the wild {foe.get('name')}.")
                for msg in (r.get("messages_since_last_call") or [])[-6:]:
                    if verbose: print("      ", msg[:110])
                turns += 1
                if not r.get("ok"):
                    if verbose: print("      ERR:", json.dumps(r.get("error"), ensure_ascii=False)[:200])
                continue
            # Too healthy: tap it gently with the weakest effective damaging move.
            ft = split_types(foe.get("types"))
            dmg = [m for m in parse_moves(me) if m["power"] > 0 and m["pp"] > 0 and eff(m["type"], ft) > 0]
            if dmg:
                weak = min(dmg, key=lambda m: m["power"] * eff(m["type"], ft))
                r = p.act({"type": "attack", "move": weak["id"]}, f"Weaken {foe.get('name')} with {weak['name']}.")
                for msg in (r.get("messages_since_last_call") or [])[-6:]:
                    if verbose: print("      ", msg[:110])
                turns += 1
                continue

        # Heal
        if frac <= use_potion_at and _potions_left(st) > 0:
            potion = find_item_id(st, "Potion")
            r = p.act({"type": "use_item", "item": potion, "target": me.get("id")}, f"Use a Potion on {me.get('name')}.")
            for msg in (r.get("messages_since_last_call") or [])[-5:]:
                if verbose: print("      ", msg[:110])
            if not r.get("ok") and verbose:
                print("      ERR:", json.dumps(r.get("error"), ensure_ascii=False)[:200])
            turns += 1
            continue

        mv, score, tgt = pick_attack(me, foes, blocked=blocked)
        if not mv:
            r = p.act({"type": "run"}, "No moves left: try to run.")
            turns += 1
            continue
        act = {"type": "attack", "move": mv["id"]}
        if len(foes) > 1:
            act["target"] = tgt.get("position")
        r = p.act(act, f"Use {mv['name']} on {tgt.get('name')}.")
        msgs = r.get("messages_since_last_call") or []
        if verbose:
            for msg in msgs[-6:]:
                print("      ", msg[:110])
            if not r.get("ok"):
                print("      ERR:", json.dumps(r.get("error"), ensure_ascii=False)[:250])
        if any("useless" in str(m) for m in msgs):
            blocked.append(mv["id"])  # e.g. Water Absorb made Surf useless: never pick it again this battle
            if verbose:
                print("      ", mv["name"], "is useless here; blocked for this battle")
        if not r.get("ok"):
            err = r.get("error")
            if isinstance(err, dict) and err.get("code") == "NOT_AVAILABLE":
                blocked.append(mv["id"])
                continue
            return p.state()
        turns += 1
    return p.state()


def handle_press_continue(st, verbose=True):
    """Press A through press_to_continue screens. Returns latest state."""
    for _ in range(8):
        sc = st.get("screen") or {}
        if not str(sc.get("kind", "")).startswith("press_to_continue"):
            return st
        if verbose and sc.get("text"):
            print("    ", str(sc.get("text"))[:130].replace("\n", " "))
        p.act({"type": "press", "button": "a"}, "Continue.")
        st = p.state()
    return st


def settle(max_steps=80, yes=True, verbose=True, use_potion_at=0.22):
    """Advance dialogues / prompts / battles until the overworld (or an unhandled screen).
    Returns (state, kind) where kind == 'overworld' when done.
    """
    st = p.state()
    for _ in range(max_steps):
        sc = st.get("screen") or {}
        kind = sc.get("kind", "")
        if kind == "overworld":
            return st, kind
        if kind.startswith("dialogue"):
            r = p.act({"type": "advance_dialogue"}, "Press next through the dialogue.")
            msgs = r.get("messages_since_last_call") or []
            if verbose and msgs:
                for m in msgs[-6:]:
                    print("    ", m[:120].replace("\n", " "))
            st = p.state()
            continue
        if kind == "yes_no":
            q = str(sc.get("question", "")).replace("\n", " ")
            ids = [e.get("id") for e in (sc.get("entries") or [])]
            if verbose: print("    YES/NO:", q[:110])
            if "option:give_up" in ids and sc.get("learning"):
                r = p.act({"type": "choose", "entry": "option:give_up"}, "Don't learn the new move.")
            elif "option:yes" not in ids and "option:no" not in ids:
                r = p.act({"type": "choose", "entry": ids[0]}, "Answer.")
            elif sc.get("learning") or "forget" in q.lower():
                r = p.act({"type": "choose", "entry": "option:forget"}, "Forget a move to learn the new one.")
            elif "nickname" in q.lower():
                r = p.act({"type": "choose", "entry": "option:no"}, "No nickname.")
            else:
                r = p.act({"type": "choose", "entry": "option:yes" if yes else "option:no"}, "Answer.")
            msgs = r.get("messages_since_last_call") or []
            if verbose:
                for m in msgs[-4:]:
                    print("      ", m[:110].replace("\n", " "))
            st = p.state(); continue
        if kind.startswith("move_select:forget"):
            # Forget a status move if we have one. If all four moves are attacks, keep them:
            # never trade a real attack (Ice Fang, Water Gun...) for a new move.
            entries = [e for e in (sc.get("entries") or [])
                       if not str(e.get("id", "")).startswith("option:") and "(new" not in str(e.get("label", ""))]
            pick = next((e for e in entries if _move_is_status(e.get("label", ""))), None)
            if pick:
                r = p.act({"type": "learn_move", "forget": pick["id"]}, f"Forget {pick.get('label')}.")
            elif kind == "move_select:forget_summary":
                new = next((e for e in (sc.get("entries") or [])
                            if "(new" in str(e.get("label", ""))), None)
                if new:
                    r = p.act({"type": "choose", "entry": new["id"]}, "Don't learn the new move.")
                else:
                    r = p.act({"type": "learn_move"}, "Keep the old moves.")
            else:
                r = p.act({"type": "learn_move"}, "Keep the old moves.")
            msgs = r.get("messages_since_last_call") or []
            if verbose:
                for m in msgs[-4:]:
                    print("      ", m[:110].replace("\n", " "))
                if not r.get("ok"):
                    print("      ERR:", json.dumps(r.get("error"), ensure_ascii=False)[:250])
            if not r.get("ok"):
                return p.state(), kind
            st = p.state(); continue
        if kind == "keyboard":
            r = p.act({"type": "choose", "entry": "option:ok"}, "Accept the default name.")
            st = p.state(); continue
        if kind.startswith("press_to_continue"):
            st = handle_press_continue(st, verbose=verbose); continue
        if kind.startswith("party:"):
            entries = [e for e in (sc.get("entries") or [])
                       if e.get("selectable", True) and str(e.get("id", "")).startswith("mon:")]
            if entries:
                r = p.act({"type": "choose", "entry": entries[0]["id"]}, "Send the next Pokemon.")
                st = p.state(); continue
            return st, kind
        if kind == "menu:battle_switch_or_keep":
            r = p.act({"type": "keep_battling"}, "Keep the current Pokemon in.")
            st = p.state()
            continue
        if kind == "battle_command":
            st = battle_loop(verbose=verbose, use_potion_at=use_potion_at)
            st = handle_press_continue(st, verbose=verbose)
            continue
        # Unknown screen: stop and let the caller decide.
        return st, kind
    return st, (st.get("screen") or {}).get("kind", "")


def walk(target, max_loops=25, verbose=True, yes=True, avoid_tall_grass=None, **go):
    """Walk with go_to handling interruptions (battles/dialogue). Returns (state, ok, last_result)."""
    last = None
    for _ in range(max_loops):
        st = p.state()
        sc = st.get("screen") or {}
        if sc.get("kind") != "overworld":
            st, kind = settle(yes=yes, verbose=verbose)
            if kind != "overworld":
                if verbose: print("  STOPPED on screen:", kind, "->", json.dumps(sc, ensure_ascii=False)[:200])
                return st, False, last
        action = {"type": "go_to", "target": target}
        action.update(go)
        if avoid_tall_grass is not None:
            action["avoid_tall_grass"] = avoid_tall_grass
        r = p.act(action, f"Walk to {target}.")
        last = r
        if verbose:
            d = str(r.get("detail"))[:130] if r.get("detail") else ""
            print(f"  go_to {target}: ok={r.get('ok')} | {d} | next={(r.get('screen') or {}).get('kind')}")
        if r.get("ok"):
            # arrived; settle anything that started right at arrival
            st = p.state()
            if (st.get("screen") or {}).get("kind") != "overworld":
                st, kind = settle(yes=yes, verbose=verbose)
                return st, kind == "overworld", last
            return st, True, last
        e = r.get("error") or {}
        if e.get("code") == "INTERRUPTED":
            for msg in (r.get("messages_since_last_call") or [])[-3:]:
                if verbose: print("     ", msg[:110].replace("\n", " "))
            continue
        if verbose: print("  ERR:", json.dumps(e, ensure_ascii=False)[:260])
        return p.state(), False, last
    return p.state(), False, last


def catch_current(targets, max_throws=2, verbose=True):
    """In a wild battle_command: catch only `targets` (set of species names). Weaken until the foe is in the red
    (<=22% HP) first, then throw. Run from anything else. Returns (state, caught_name_or_None)."""
    targets = {t.upper() for t in targets}
    before = {m.get("name") for m in (p.state().get("team") or []) if isinstance(m, dict)}
    throws = 0
    for _ in range(40):
        st = p.state()
        sc = st.get("screen") or {}
        if sc.get("kind") != "battle_command":
            break
        me, foes = battle_info(st)
        if not me or not foes:
            break
        foe = foes[0]
        fcur, fmx = p.hp(foe)
        ffrac = fcur / max(fmx, 1)
        name = str(foe.get("name", "")).upper()
        wild = (st.get("battle") or {}).get("kind") == "wild"
        if not wild or name not in targets:
            r = p.act({"type": "run"}, f"Run from the wild {foe.get('name')}.")
            if verbose: print("    run:", (r.get("messages_since_last_call") or [""])[-1][:80])
            continue
        if ffrac <= 0.22:
            ball = find_item_id(st, "Ball")
            if not ball or throws >= max_throws:
                r = p.act({"type": "run"}, "Out of balls: run.")
                continue
            r = p.act({"type": "throw_ball", "ball": ball}, f"Throw a ball at the weakened {foe.get('name')}.")
            throws += 1
            for msg in (r.get("messages_since_last_call") or [])[-5:]:
                if verbose: print("      ", msg[:110])
            if not r.get("ok") and verbose:
                print("      ERR:", json.dumps(r.get("error"), ensure_ascii=False)[:200])
            continue
        # weaken gently: weakest effective damaging move
        ft = split_types(foe.get("types"))
        dmg = [m for m in parse_moves(me) if m["power"] > 0 and m["pp"] > 0 and eff(m["type"], ft) > 0]
        if not dmg:
            r = p.act({"type": "run"}, "No safe weakening move: run.")
            continue
        weak = min(dmg, key=lambda m: m["power"] * eff(m["type"], ft))
        r = p.act({"type": "attack", "move": weak["id"]}, f"Weaken {foe.get('name')} with {weak['name']}.")
        for msg in (r.get("messages_since_last_call") or [])[-5:]:
            if verbose: print("      ", msg[:110])
    st = p.state()
    if (st.get("screen") or {}).get("kind") != "overworld":
        st, _ = settle(verbose=verbose)
    after = {m.get("name") for m in (st.get("team") or []) if isinstance(m, dict)}
    new = list(after - before)
    return st, (new[0] if new else None)


STATUS_MOVES = {
    "Leer", "Growl", "Tail Whip", "Sand-Attack", "String Shot", "Harden", "Defense Curl", "Screech",
    "Charm", "Hypnosis", "Thunder Wave", "Toxic", "Sleep Powder", "Stun Spore", "Poison Powder",
    "Supersonic", "Confuse Ray", "Scary Face", "Mean Look", "Roar", "Whirlwind", "Splash", "Growth",
    "Agility", "Amnesia", "Recover", "Rest", "Protect", "Detect", "Endure", "Double Team", "Minimize",
    "Focus Energy", "Swords Dance", "Curse", "Substitute", "Sweet Kiss", "Attract", "Captivate", "Swagger",
    "Foresight", "Odor Sleuth", "Psych Up", "Rain Dance", "Sunny Day", "Sandstorm", "Hail", "Light Screen",
    "Reflect", "Safeguard", "Mist", "Flash", "Teleport", "Soft-Boiled", "Milk Drink", "Synthesis", "Moonlight",
    "Morning Sun", "Baton Pass", "Encore", "Disable", "Spite", "Grudge", "Destiny Bond", "Perish Song",
}


def _move_is_status(label):
    name = str(label).split("(")[0].strip()
    return name in STATUS_MOVES


def short_pp(mon):
    """Total PP from short team move strings like 'Vine Whip 15/15'."""
    total = 0
    for s in (mon or {}).get("moves", []):
        m = re.search(r"(\d+)/(\d+)\s*$", str(s))
        if m:
            total += int(m.group(1))
    return total


def farm(deadline_seconds=40, max_battles=3, trainee="BELLSPROUT", leader="TOTODILE", verbose=True):
    """Farm wild Pokemon near a center. `trainee` gets EXP when the foe is easy; `leader` handles the rest.
    Stops on its own when the trainee is low on HP/PP or the leader is low, so the caller can go heal."""
    end = time.time() + deadline_seconds
    battles = 0
    while time.time() < end and battles < max_battles:
        st = p.state()
        if (st.get("screen") or {}).get("kind") != "overworld":
            st, kind = settle(verbose=False)
            if kind != "overworld":
                return st
        r = p.act({"type": "find_encounter"}, "Farm wild Pokemon for levels.")
        st = p.state()
        if (st.get("screen") or {}).get("kind") != "battle_command":
            continue
        if (st.get("battle") or {}).get("kind") != "wild":
            st = battle_loop(verbose=verbose)
            continue
        battles += 1
        while time.time() < end:
            st = p.state()
            if (st.get("screen") or {}).get("kind") != "battle_command":
                break
            me, foes = battle_info(st)
            if not me or not foes:
                break
            foe = foes[0]
            team = {m.get("name"): m for m in (st.get("team") or []) if isinstance(m, dict)}
            tr = team.get(trainee); ld = team.get(leader)
            tr_hp, _ = p.hp(tr) if tr else (0, 1)
            ld_hp, _ = p.hp(ld) if ld else (0, 1)
            tr_pp = short_pp(tr)
            foe_name = str(foe.get("name", "")).upper()
            foe_types = split_types(foe.get("types"))
            if me.get("name", "").upper() == leader.upper() and tr and tr_hp >= 10 and tr_pp > 0 \
                    and foe_name not in ("PIDGEY", "BELLSPROUT") and eff("Grass", foe_types) >= 1.0:
                sr = p.act({"type": "switch", "pokemon": tr["id"]}, f"Switch {trainee} in for EXP.")
                if verbose:
                    print("      switch in:", "ok" if sr.get("ok") else json.dumps(sr.get("error"), ensure_ascii=False)[:140])
                if sr.get("ok"):
                    continue
                if (p.state().get("screen") or {}).get("kind") != "battle_command":
                    break
            if me.get("name", "").upper() == trainee.upper() and (tr_hp <= 5 or tr_pp == 0) and ld and ld_hp > 0:
                sr = p.act({"type": "switch", "pokemon": ld["id"]}, f"Switch {leader} in.")
                if verbose:
                    print("      switch out:", "ok" if sr.get("ok") else json.dumps(sr.get("error"), ensure_ascii=False)[:140])
                if sr.get("ok"):
                    continue
                if (p.state().get("screen") or {}).get("kind") != "battle_command":
                    break
            mv, score = choose_move(me, foe)
            if not mv or score <= 0.01:
                r = p.act({"type": "run"}, "Run.")
            else:
                r = p.act({"type": "attack", "move": mv["id"]}, f"Use {mv['name']}.")
            if verbose:
                for msg in (r.get("messages_since_last_call") or [])[-3:]:
                    print("      ", msg[:100])
        st, kind = settle(verbose=False)
        team = {m.get("name"): m for m in (st.get("team") or []) if isinstance(m, dict)}
        tr = team.get(trainee); ld = team.get(leader)
        if tr and (p.hp(tr)[0] < 10 or short_pp(tr) <= 2):
            if verbose: print("   stop: trainee needs a heal")
            break
        if ld and p.hp(ld)[0] < 8:
            if verbose: print("   stop: leader needs a heal")
            break
    if verbose:
        print("   battles this run:", battles)
    return p.state()


def use_item(item, target=None, count=None):
    a = {"type": "use_item", "item": item}
    if target: a["target"] = target
    if count: a["items"] = [{"item": item, "quantity": count}]
    return p.act(a, f"Use {item}.")


if __name__ == "__main__":
    print(short(p.state()))
