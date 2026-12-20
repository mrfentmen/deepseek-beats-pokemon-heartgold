"""Background walker: run.py <targets...> ; walks accept_one_way, settles battles, grabs items."""
import sys, json, time
sys.path.insert(0, "tools")
import _go, bot, playlib as p


def settle():
    for _ in range(8):
        s = p.call("get_state", {"detail": "full"})
        sc = s.get("screen") or {}
        k = sc.get("kind")
        if k == "overworld":
            return True
        if k in ("battle_command", "party:battle_replace_fainted"):
            s, k = bot.settle(verbose=False, max_steps=200, use_potion_at=0.35)
            if k == "overworld":
                return True
            continue
        if k == "yes_no":
            ids = [e.get("id") for e in (sc.get("entries") or [])]
            pick = "option:give_up" if "option:give_up" in ids else ("option:yes" if "option:yes" in ids else (ids[0] if ids else None))
            if pick:
                p.act({"type": "choose", "entry": pick}, "Answer.")
            continue
        if k == "menu:multichoice":
            ents = sc.get("entries") or []
            if ents:
                p.act({"type": "choose", "entry": ents[0]["id"]}, "Pick first.")
            continue
        if k == "context_menu":
            ents = sc.get("entries") or []
            pick = [e for e in ents if e.get("id") == "option:forget"]
            if ents:
                p.act({"type": "choose", "entry": (pick[0] if pick else ents[0])["id"]}, "Pick.")
            continue
        if k == "move_select:forget_in_battle":
            ents = sc.get("entries") or []
            nn = [e for e in ents if "don't learn" in str(e.get("label", ""))]
            if ents:
                p.act({"type": "choose", "entry": (nn[0] if nn else ents[-1])["id"]}, "Skip move.")
            continue
        r = p.act({"type": "advance_dialogue"}, "Next.")
        if not r.get("ok"):
            p.act({"type": "step"}, "Step.")
    return False


def main():
    targets = sys.argv[1:]
    t0 = time.time()
    i = 0
    while time.time() - t0 < 3600 and i < len(targets):
        s = p.state()
        k = (s.get("screen") or {}).get("kind")
        if k != "overworld":
            settle()
            continue
        t = targets[i]
        if str(t).startswith("item:"):
            tg = [a.get("target") for a in (s.get("actions") or []) if isinstance(a, dict) and a.get("type") == "interact"]
            if tg and any(t in json.dumps(x) for x in tg):
                r = p.act({"type": "interact", "target": t}, "Pick up %s." % t)
                if r.get("ok"):
                    for m in (r.get("messages_since_last_call") or [])[-2:]:
                        _go.log("  ", str(m)[:160])
                    settle()
                    i += 1
                    continue
                _go.log("interact failed:", json.dumps(r.get("error"))[:120])
            r = p.act({"type": "go_to", "target": t, "accept_one_way": True}, "Go to %s." % t)
            if r.get("ok"):
                _go.log("walked to", t, json.dumps(r.get("detail"))[:100])
                continue
            _go.log("item go_to fail:", json.dumps(r.get("error"))[:130])
            settle()
            continue
        pos = s.get("position") or {}
        _go.log("at", pos.get("map"), pos.get("x"), pos.get("y"), "->", t)
        r = p.act({"type": "go_to", "target": t, "accept_one_way": True}, "Go to %s." % t)
        if r.get("ok"):
            _go.log("reached", t, json.dumps(r.get("detail"))[:130])
            i += 1
        else:
            _go.log("interrupted:", json.dumps(r.get("error"))[:130])
            settle()
    _go.log("DONE" if i >= len(targets) else "BUDGET OUT", "i=", i)
    print("FINAL:", json.dumps(p.state().get("position"))[:120], (p.state().get("screen") or {}).get("kind"))


main()
