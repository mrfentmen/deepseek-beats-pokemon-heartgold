"""Helpers for gym-leader number pickup, phone calls and rematch fights (HGSS)."""
import sys, json, time, os, re
sys.path.insert(0, "tools"); sys.path.insert(0, "/tmp")
import playlib as p, bot, candy2, travel

def st():
    return p.call("get_state", {"detail": "full"})

def screen(s=None):
    return (s or st()).get("screen") or {}

def kind(s=None):
    return screen(s).get("kind", "")

def pos(s=None):
    s = s or st()
    q = s.get("position") or {}
    return "%s (%s,%s)" % (q.get("map"), q.get("x"), q.get("y"))

def hp_frac(mon):
    try:
        c, m = [int(x) for x in str(mon.get("hp", "0/1")).split("/")]
        return c, m
    except Exception:
        return 0, 1

def team(s=None):
    s = s or st()
    return [(m.get("name"), m.get("level"), m.get("hp")) for m in (s.get("team") or []) if isinstance(m, dict)]

def targets_left(s=None):
    s = s or st()
    tgt = {"FERALIGATR": 95, "MEWTWO": 90, "LUGIA": 80, "GRAVELER": 82}
    by = {m.get("name"): int(m.get("level") or 0) for m in (s.get("team") or []) if isinstance(m, dict)}
    out = []
    for n, t in tgt.items():
        if by.get(n, 0) < t:
            out.append("%s %s/%s" % (n, by.get(n), t))
    return out

def battle_loop2(max_turns=120, verbose=True, log=print):
    """Best-move attacks; potions when low; switch when the active mon has a bad matchup."""
    blocked = []
    turns = 0
    while turns < max_turns:
        s = p.state()
        k = kind(s)
        if k != "battle_command":
            return s
        me, foes = bot.battle_info(s)
        if not me or not foes:
            return s
        foe = foes[0]
        moves = [m for m in bot.parse_moves(me) if m["id"] not in blocked and m["pp"] > 0]
        mv, sc = bot.choose_move(me, foe, moves=moves)
        if verbose:
            log("  %s %s vs %s %s (turn %d)" % (me.get("name"), me.get("hp"), foe.get("name"), foe.get("hp"), turns + 1))
        cur_hp, mx_hp = hp_frac(me)
        bagtxt = str((s.get("bag") or {}).get("medicine") or "")
        if cur_hp > 0 and cur_hp * 100 <= mx_hp * 35:
            healed = False
            for it_name, it in (("Full Restore", "item:23"), ("Max Potion", "item:24"), ("Hyper Potion", "item:25")):
                if (it + " ") in bagtxt:
                    r = p.act({"type": "use_item", "item": it, "target": me["id"]}, "Heal %s." % me.get("name"))
                    log("  heal-item %s %s on %s %s" % (it_name, it, me.get("name"), r.get("ok")))
                    turns += 1
                    healed = True
                    break
            if healed:
                continue
        team_list = s.get("team") or []
        best_alt, best_sc = None, 0.02
        for t in team_list:
            if t.get("id") == me.get("id"):
                continue
            c, m = hp_frac(t)
            if c <= 0 or c * 10 < m * 4:
                continue
            m2, s2 = bot.choose_move(t, foe, moves=bot.parse_moves(t))
            if s2 > best_sc:
                best_alt, best_sc = t, s2
        want_switch = False
        if sc <= 0.02:
            want_switch = best_alt is not None and best_sc > 0.02
        elif sc < 120 and best_alt is not None and best_sc >= 120 and best_sc > sc * 1.5:
            want_switch = True
        if want_switch:
            r = p.act({"type": "switch", "pokemon": best_alt["id"]}, "Switch to %s." % best_alt.get("name"))
            log("  switch -> %s %s %s" % (best_alt.get("name"), r.get("ok"), str(r.get("detail") or r.get("error"))[:60]))
            turns += 1
            continue
        if not mv:
            mv = {"id": "move:165", "name": "Struggle"}
        r = p.act({"type": "attack", "move": mv["id"]}, "Use %s." % mv.get("name"))
        msgs = r.get("messages_since_last_call") or []
        if verbose:
            for x in msgs[-5:]:
                log("      ", str(x)[:120])
            if not r.get("ok"):
                log("      ERR:", json.dumps(r.get("error"), ensure_ascii=False)[:200])
        if any("useless" in str(x) for x in msgs):
            blocked.append(mv["id"])
        if not r.get("ok"):
            err = r.get("error")
            if isinstance(err, dict) and err.get("code") == "NOT_AVAILABLE":
                blocked.append(mv["id"])
                continue
        turns += 1
    return p.state()

def settle2(maxn=30, log=print, yesno="no", msgs_out=None):
    """Get back to overworld: battles are fought, dialogue advanced, yes/no answered (default no)."""
    for i in range(maxn):
        s = st(); k = kind(s)
        if k == "overworld":
            return s
        if k == "battle_command":
            battle_loop2(verbose=False, log=log)
            continue
        if k == "yes_no":
            q = str(screen(s).get("question") or "")
            log("    yes_no Q:", q[:160], "->", yesno)
            r = p.act({"type": "choose", "entry": "option:%s" % yesno}, "Answer %s." % yesno)
            if not r.get("ok"):
                p.act({"type": "press", "button": "b" if yesno == "no" else "a"}, "Key.")
            continue
        if k == "dialogue:field":
            r = p.act({"type": "advance_dialogue"}, "Advance.")
            for m in (r.get("messages_since_last_call") or []):
                log("    dlg:", str(m)[:170])
                if msgs_out is not None:
                    msgs_out.append(str(m))
            continue
        try:
            candy2.settle()
        except Exception as e:
            log("  settle err", repr(e)[:100])
    return st()

def goto(target, tries=14, one_way=True, log=print):
    for i in range(tries):
        settle2(log=log)
        args = {"type": "go_to", "target": target}
        if one_way:
            args["accept_one_way"] = True
        r = p.act(args, "Go to %s." % target)
        if r.get("ok"):
            d = str(r.get("detail", ""))
            log("  goto %s ok: %s" % (target, d[:110]))
            return d
        e = r.get("error") or {}
        if e.get("code") == "INTERRUPTED":
            continue
        log("  goto %s ERR: %s" % (target, json.dumps(e)[:220]))
        return None
    log("  goto %s: too many interruptions" % target)
    return None

def fly_to(city, log=print):
    s = settle2(log=log)
    m = str((s.get("position") or {}).get("map") or "")
    if "(" in m:
        goto(m.split(" (")[0], log=log)
        settle2(log=log)
    r = p.act({"type": "fly", "destination": city}, "Fly to %s." % city)
    log("  fly %s: %s %s" % (city, r.get("ok"), str(r.get("detail") or r.get("error"))[:130]))
    if not r.get("ok"):
        return False
    settle2(log=log)
    return True

def interact_targets(s=None):
    s = s or st()
    for a in s.get("actions", []):
        if isinstance(a, dict) and a.get("type") == "interact":
            return [str(t) for t in a.get("target", [])]
    return []

def find_person(name, s=None):
    for t in interact_targets(s):
        if name.lower() in t.lower():
            m = re.match(r"(person:\d+)", t)
            if m:
                return m.group(1), t
    return None, None

def talk(target, log=print, yesno="no", msgs_out=None):
    r = p.act({"type": "interact", "target": target}, "Talk to %s." % target)
    log("  interact %s: %s %s" % (target, r.get("ok"), str(r.get("detail") or r.get("error"))[:100]))
    for m in (r.get("messages_since_last_call") or [])[-6:]:
        log("    ", str(m)[:160])
        if msgs_out is not None:
            msgs_out.append(str(m))
    return settle2(log=log, yesno=yesno, msgs_out=msgs_out)

def pick_lead(s=None):
    """Lead with the target that has the most levels left (ties: lowest level)."""
    s = s or st()
    tgt = {"FERALIGATR": 95, "MEWTWO": 90, "LUGIA": 80, "GRAVELER": 82}
    lst = [m for m in (s.get("team") or []) if isinstance(m, dict)]
    d = []
    for n, t in tgt.items():
        m = next((x for x in lst if x.get("name") == n), None)
        if m and int(m.get("level") or 0) < t:
            d.append((t - int(m["level"]), int(m["level"]), n))
    if not d:
        return None
    d.sort(key=lambda x: (-x[0], x[1]))
    return d[0][2]

def lead_order(name, log=print):
    s = settle2(log=log)
    lst = [m for m in (s.get("team") or []) if isinstance(m, dict)]
    if lst and str(lst[0].get("name", "")).upper() == name:
        return True
    m0 = next((m for m in lst if m.get("name") == name), None)
    if not m0:
        return False
    order = [m0["id"]] + [m["id"] for m in lst if m["id"] != m0["id"]]
    r = p.act({"type": "reorder_party", "order": order}, "Lead with %s." % name)
    log("  lead -> %s %s" % (name, r.get("ok")))
    return bool(r.get("ok"))

def heal_center(target, log=print):
    """Go into the Pokecenter map given by target and use the heal action."""
    s = settle2(log=log)
    m = str((s.get("position") or {}).get("map") or "")
    if "Pokecenter" not in m and "Pok\u00e9mon Center" not in m:
        goto(target, log=log)
        s = settle2(log=log)
        m = str((s.get("position") or {}).get("map") or "")
    if "Pokecenter" not in m and "Pok\u00e9mon Center" not in m:
        log("  heal_center: not in center (%s)" % m)
        return False
    r = p.act({"type": "heal"}, "Heal team.")
    log("  heal_center: %s %s" % (r.get("ok"), str(r.get("detail") or r.get("error"))[:80]))
    settle2(log=log); settle2(log=log)
    return True

def open_phone(log=print):
    """From overworld: open Pokegear phone contacts list."""
    s = st()
    if kind(s) != "overworld":
        log("  open_phone: not overworld (%s)" % kind(s)); return False
    p.act({"type": "press", "button": "x"}, "Open menu.")
    s = st()
    for i in range(16):
        sc = screen(s); k = sc.get("kind"); hl = sc.get("highlighted")
        if k == "menu:phone_contacts":
            return True
        if k != "menu:start_menu":
            log("  open_phone: unexpected screen %s" % k); return False
        if hl == "option:pokegear":
            p.act({"type": "press", "button": "a"}, "Open pokegear.")
            s = st()
            continue
        b = "down" if hl in ("option:pokemon", "option:bag", "option:pokedex") else "left"
        p.act({"type": "press", "button": b}, "Move %s." % b)
        s = st()
    return kind() == "menu:phone_contacts"

def phone_call(name, log=print, agree=True, msgs_out=None):
    """Open contacts, find name, press Call, finish the call dialogue. Returns True if dialed."""
    if not open_phone(log=log):
        return False
    hit = None
    for i in range(45):
        s = st(); sc = screen(s)
        if sc.get("kind") != "menu:phone_contacts":
            log("  phone: list gone (%s)" % sc.get("kind")); return False
        vis = [(e.get("id"), e.get("label"), e.get("touch")) for e in (sc.get("entries") or [])
               if str(e.get("id", "")).startswith("contact") and e.get("touch")]
        hit = next((v for v in vis if str(v[1]).lower() == name.lower()), None)
        if not hit:
            hit = next((v for v in vis if name.lower() in str(v[1]).lower()), None)
        if hit:
            break
        p.act({"type": "touch", "x": 242, "y": 132}, "Scroll contacts.")
        time.sleep(0.15)
    if not hit:
        log("  phone: contact %s not found" % name); return False
    r = p.act({"type": "choose", "entry": hit[0]}, "Open %s." % hit[1])
    if not r.get("ok"):
        log("  phone: choose contact failed: %s" % str(r.get("error"))[:120]); return False
    s = st(); sc = screen(s)
    call_id = next((e.get("id") for e in (sc.get("entries") or []) if str(e.get("label", "")).lower().startswith("call")), None)
    if not call_id:
        log("  phone: no Call entry: %s" % json.dumps(sc)[:200]); return False
    r = p.act({"type": "choose", "entry": call_id}, "Call %s." % name)
    log("  phone: call %s -> %s" % (name, r.get("ok")))
    if msgs_out is not None:
        msgs_out.extend(str(m) for m in (r.get("messages_since_last_call") or []))
    # finish the call
    for i in range(60):
        s = st(); k = kind(s); sc = screen(s)
        if k == "overworld":
            return True
        if k == "dialogue:phone":
            r = p.act({"type": "advance_dialogue"}, "Advance call.")
            for m in (r.get("messages_since_last_call") or []):
                log("    ph:", str(m)[:170])
                if msgs_out is not None:
                    msgs_out.append(str(m))
            time.sleep(0.05)
            continue
        if k == "yes_no":
            q = str(sc.get("question") or "")
            ans = "yes" if agree else "no"
            log("    ph yes_no: %s -> %s" % (q[:100], ans))
            r = p.act({"type": "choose", "entry": "option:" + ans}, "Answer " + ans)
            if not r.get("ok"):
                p.act({"type": "press", "button": "a" if agree else "b"}, "Key.")
            continue
        if k == "dialogue:field":
            r = p.act({"type": "advance_dialogue"}, "Advance.")
            for m in (r.get("messages_since_last_call") or []):
                log("    dlg:", str(m)[:170])
                if msgs_out is not None:
                    msgs_out.append(str(m))
            continue
        # anything else
        try:
            candy2.settle()
        except Exception as e:
            log("  phone settle err", repr(e)[:80])
    return False
