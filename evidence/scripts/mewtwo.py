import sys, json
sys.path.insert(0, "tools"); sys.path.insert(0, "/tmp")
import bot, playlib as p

ORDER = ["Ice Fang", "Whirlpool", "Waterfall", "Extrasensory", "Rock Smash", "AncientPower", "Aeroblast",
         "Rock Throw", "Strength", "Rock Climb", "Punishment", "Sacred Fire", "Fire Blast", "Metronome", "Fly"]


def pp_left(m):
    try:
        return int(m.rsplit(" ", 1)[-1].split("/")[0])
    except Exception:
        return 0


def mv_id(me, name):
    for m in (me.get("moves") or []):
        if name in m and pp_left(m) > 0:
            return m.split()[0]
    return None


def any_move(me):
    for nm in ORDER:
        i = mv_id(me, nm)
        if i:
            return i, nm
    return None, None


def policy(me, foe):
    name = (me.get("name") or "").upper()
    fcur, fmx = p.hp(foe)
    if fcur <= 0.22 * fmx:
        return ("ball", None)
    if name == "FERALIGATR":
        want = "Ice Fang" if fcur > 165 else "Whirlpool"
    elif name in ("HO-OH", "TOGETIC"):
        want = "Extrasensory"
    elif name == "GRAVELER":
        want = "Rock Smash"
    elif name == "LUGIA":
        if fcur > 130:
            want = "Aeroblast"
        elif fcur > 62:
            want = "AncientPower"
        else:
            return ("ball", None)
    else:
        want = "Extrasensory"
    mid = mv_id(me, want)
    if not mid:
        mid, want = any_move(me)
    if not mid:
        return ("ball", None)
    return ("attack", mid)


def log_msgs(r, n=6):
    for m in (r.get("messages_since_last_call") or [])[-n:]:
        print("      ", str(m)[:120].replace("\n", " "), flush=True)


def play_attempt(max_turns=150):
    """Fight/catch Mewtwo from battle_command to overworld. Returns outcome string."""
    outcome = None
    for t in range(max_turns):
        st = p.state()
        sc = st.get("screen") or {}
        k = sc.get("kind", "")
        if k == "overworld":
            break
        if k == "battle_command":
            me, foes = bot.battle_info(st)
            if not me or not foes:
                print("   no battlers", json.dumps(st.get("battle"))[:200]); break
            foe = foes[0]
            kind, mid = policy(me, foe)
            if kind == "ball":
                r = p.act({"type": "throw_ball", "ball": "item:2"}, "Throw Ultra Ball at MEWTWO.")
            else:
                r = p.act({"type": "attack", "move": mid}, "Chip MEWTWO.")
            ms = r.get("messages_since_last_call") or []
            print(f"  t{t+1} {me.get('name')} {me.get('hp')} | MEWTWO {foe.get('hp')} | {kind} {mid}", flush=True)
            log_msgs(r, 8)
            joined = " ".join(str(x) for x in ms)
            if "Gotcha" in joined:
                outcome = "CAUGHT"
            if any("MEWTWO" in str(x).upper() and "fainted" in str(x).lower() for x in ms):
                outcome = "FAINT"
            if "whited out" in joined.lower() or "no more" in joined.lower():
                outcome = "WIPE"
            if outcome:
                print("  >>>", outcome, flush=True)
                break
            if not r.get("ok"):
                print("   ERR:", json.dumps(r.get("error"))[:200], flush=True)
            continue
        if k.startswith("party:"):
            entries = [e for e in (sc.get("entries") or [])
                       if e.get("selectable", True) and str(e.get("id", "")).startswith("mon:")]
            team = {m.get("id"): m for m in (st.get("team") or [])}
            pick = next((e for e in entries if team.get(e["id"]) and not str(team[e["id"]].get("hp", "")).startswith("0/")), None)
            if pick is None and entries:
                pick = entries[0]
            if pick:
                r = p.act({"type": "choose", "entry": pick["id"]}, "Send next mon.")
                print(f"  [{k}] -> {pick.get('label')}", flush=True)
                log_msgs(r, 4)
            else:
                print("  party screen, no entries", json.dumps(sc)[:200]); break
            continue
        if k == "menu:battle_switch_or_keep":
            p.act({"type": "keep_battling"}, "Keep battling."); continue
        if k == "yes_no":
            q = str(sc.get("question", "")).replace("\n", " ")
            ids = [e.get("id") for e in (sc.get("entries") or [])]
            print("  YES/NO:", q[:120])
            if "option:no" in ids and ("learn" in q.lower() or "delete" in q.lower() or "forget" in q.lower()):
                p.act({"type": "choose", "entry": "option:no"}, "No.")
            elif "option:yes" in ids:
                p.act({"type": "choose", "entry": "option:yes"}, "Yes.")
            else:
                p.act({"type": "choose", "entry": ids[0]}, "Ok.")
            continue
        if k.startswith("press_to_continue") or k.startswith("dialogue"):
            p.act({"type": "press", "button": "a"}, "Continue.")
            continue
        if k.startswith("move_select"):
            p.act({"type": "learn_move"}, "Keep old moves.")
            continue
        print("  other screen:", k, json.dumps(sc)[:200])
        p.act({"type": "press", "button": "b"}, "Back.")
        if k in ("menu:start_menu", "bag"):
            p.act({"type": "press", "button": "b"}, "Back.")
    return outcome


if __name__ == "__main__":
    st = p.state()
    if (st.get("screen") or {}).get("kind") == "overworld":
        r = p.act({"type": "interact", "target": "person:14"}, "Talk to Mewtwo.")
        log_msgs(r, 5)
    out = play_attempt()
    print("OUTCOME:", out)
    st = p.state()
    print("screen:", (st.get("screen") or {}).get("kind"))
    st2 = p.call("get_state", {"detail": "full"})
    print("team:", [(m.get("name"), m.get("level"), m.get("hp")) for m in (st2.get("team") or []) if isinstance(m, dict)])
    print("balls:", (st2.get("bag") or {}).get("balls"))
