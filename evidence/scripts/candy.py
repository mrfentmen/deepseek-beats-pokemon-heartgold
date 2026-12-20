import sys, json
sys.path.insert(0, "tools"); sys.path.insert(0, "/tmp")
import bot, playlib as p, adv

# (dx, dy from spot to the tile we stand on, facing text, press button to face the spot)
DIRS = [(-1, 0, "east", "right"), (1, 0, "west", "left"), (0, -1, "south", "down"), (0, 1, "north", "up")]


def settle_screen():
    st = p.call("get_state", {"detail": "full"})
    k = (st.get("screen") or {}).get("kind")
    if k in ("dialogue:field", "yes_no"):
        st = adv.adv()
    elif k not in ("overworld", None):
        st, kind = bot.settle(verbose=False, max_steps=200)
        st = adv.adv()
    return st


def try_pick(x, y, label=""):
    st = settle_screen()
    for dx, dy, dname, btn in DIRS:
        sx, sy = x + dx, y + dy
        r = p.act({"type": "go_to", "x": sx, "y": sy}, "Walk next to %s at %s,%s." % (label, x, y))
        if not r.get("ok"):
            k = (r.get("screen") or {}).get("kind")
            if k in ("dialogue:field", "yes_no"):
                adv.adv()
            continue
        p.act({"type": "press", "button": btn}, "Face the spot.")
        r = p.act({"type": "press", "button": "a"}, "Press A.")
        msgs = r.get("messages_since_last_call") or []
        print("  stand", (sx, sy), "->", json.dumps(msgs)[:200], flush=True)
        st = adv.adv()
        st2 = p.call("get_state", {"detail": "full"})
        med = str((st2.get("bag") or {}).get("medicine") or "")
        print("  medicine:", med, flush=True)
        return msgs
    print("  could not reach a neighbour of", (x, y), flush=True)
    return None


if __name__ == "__main__":
    x = int(sys.argv[1]); y = int(sys.argv[2]); label = sys.argv[3] if len(sys.argv) > 3 else ""
    try_pick(x, y, label)
