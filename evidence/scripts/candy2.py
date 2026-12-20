import sys, json, time
sys.path.insert(0, "tools"); sys.path.insert(0, "/tmp")
import bot, playlib as p, adv

# direction -> (step vector towards spot)
VEC = {"east": (1, 0), "west": (-1, 0), "south": (0, 1), "north": (0, -1)}


def settle():
    st = p.call("get_state", {"detail": "full"})
    k = (st.get("screen") or {}).get("kind")
    if k in ("dialogue:field", "dialogue:sign", "press_to_continue", "yes_no"):
        st = adv.adv()
    elif k not in ("overworld", None):
        try:
            st, kind = bot.settle(verbose=False, max_steps=200)
        except Exception as e:
            print("settle err", e)
        st = adv.adv()
    return st


def pick(x, y, label=""):
    """Stand 2 tiles from spot, step 2 toward it (ending adjacent, facing it), press A."""
    st = settle()
    for d, (dx, dy) in VEC.items():
        if (st.get("position") or {}).get("map") != (prev_map[0] if prev_map else None):
            pass
        sx, sy = x - 3 * dx, y - 3 * dy
        r = p.act({"type": "go_to", "x": sx, "y": sy}, "Walk to %s,%s near %s." % (sx, sy, label))
        if not r.get("ok"):
            k = (r.get("screen") or {}).get("kind")
            if k and k != "overworld":
                st = settle()
                r2 = p.act({"type": "go_to", "x": sx, "y": sy}, "Retry %s,%s." % (sx, sy))
                if not r2.get("ok"):
                    continue
            else:
                continue
        r = p.act({"type": "step", "direction": d, "tiles": 2}, "Step %s 2." % d)
        if not r.get("ok"):
            continue
        pos = r.get("position") or {}
        if (pos.get("x"), pos.get("y")) != (x - dx, y - dy):
            # ended somewhere else (blocked); recover and try next direction
            continue
        r = p.act({"type": "press", "button": "a"}, "Press A.")
        msgs = r.get("messages_since_last_call") or []
        print("  [%s] dir=%s msgs=%s" % (label, d, json.dumps(msgs)[:200]), flush=True)
        st = settle()
        if any("Rare Candy" in m or "found" in m.lower() for m in msgs):
            st2 = p.call("get_state", {"detail": "full"})
            print("  GOT", label, "| medicine:", (st2.get("bag") or {}).get("medicine"), flush=True)
            return True
        # not here; continue trying other sides
    print("  FAILED", label, (x, y), flush=True)
    return False


prev_map = [None]


if __name__ == "__main__":
    x = int(sys.argv[1]); y = int(sys.argv[2]); label = sys.argv[3] if len(sys.argv) > 3 else ""
    st = p.call("get_state", {"detail": "full"})
    prev_map[0] = (st.get("position") or {}).get("map")
    pick(x, y, label)
