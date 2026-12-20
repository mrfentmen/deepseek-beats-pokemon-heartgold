import sys, json
sys.path.insert(0, "tools"); sys.path.insert(0, "/tmp")
import bot, playlib as p, adv, candy2


def settle():
    return candy2.settle()


def travel(target, want=None, tries=14, accept_one_way=False):
    """Repeatedly go_to target until map contains `want` (or ok). Handles wild battles/dialogue."""
    for i in range(tries):
        st = settle()
        m = (st.get("position") or {}).get("map") or ""
        if want and want in m:
            return st, True
        st = p.call("get_state", {"detail": "full"})
        k = (st.get("screen") or {}).get("kind")
        if k == "battle_command":
            bot.settle(verbose=False, max_steps=150)
            continue
        if k != "overworld":
            settle(); continue
        args = {"type": "go_to", "target": target}
        if accept_one_way:
            args["accept_one_way"] = True
        r = p.act(args, "Go to %s." % target)
        ok = r.get("ok")
        msg = str(r.get("detail") or r.get("error") or "")[:120]
        print("  travel", target, i, ok, msg, flush=True)
        if ok and not want:
            return settle(), True
        if not ok:
            e = r.get("error") or {}
            code = e.get("code")
            if code == "INVALID_PARAM":
                return st, False
            if code == "BATTLE" or (r.get("screen") or {}).get("kind") == "battle_command":
                bot.settle(verbose=False, max_steps=150)
        # after a successful go_to to a map name, loop re-checks the map
    return settle(), False


def fly(dest):
    st = settle()
    m = (st.get("position") or {}).get("map") or ""
    if "(" in m:  # indoors
        # try to leave building by map name of parent (strip parens)
        parent = m.split(" (")[0]
        print("  indoors on", m, "-> leaving via", parent, flush=True)
    r = p.act({"type": "fly", "destination": dest}, "Fly to %s." % dest)
    print("  fly:", dest, r.get("ok"), str(r.get("detail") or r.get("error"))[:150], flush=True)
    st = adv.adv()
    return st
