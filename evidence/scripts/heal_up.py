import sys, json
sys.path.insert(0, "tools"); sys.path.insert(0, "/tmp")
import playlib as p, candy2


def hp_pair(mon):
    try:
        c, m = [int(x) for x in str(mon.get("hp", "0/1")).split("/")]
        return c, m
    except Exception:
        return 0, 1


def state():
    return p.call("get_state", {"detail": "full"})


def main():
    st = state()
    if (st.get("screen") or {}).get("kind") != "overworld":
        st = candy2.settle()
        st = state()
    print("before:", [(m.get("name"), m.get("hp")) for m in st["team"]], flush=True)
    # 1) revive the fainted
    for m in st["team"]:
        c, mx = hp_pair(m)
        if c <= 0:
            r = p.act({"type": "use_item", "item": "item:28", "target": m["id"]}, "Revive %s." % m.get("name"))
            print("  revive", m.get("name"), r.get("ok"), str(r.get("detail") or r.get("error"))[:90], flush=True)
    st = state()
    # 2) heal the hurt (Full Restore if we have one, else Hyper Potion)
    for m in st["team"]:
        c, mx = hp_pair(m)
        if 0 < c < mx:
            bag = str((st.get("bag") or {}).get("medicine") or "")
            item = "item:23" if "Full Restore x" in bag else "item:25"
            r = p.act({"type": "use_item", "item": item, "target": m["id"]}, "Heal %s." % m.get("name"))
            print("  heal", m.get("name"), item, r.get("ok"), str(r.get("detail") or r.get("error"))[:90], flush=True)
    st = state()
    print("after:", [(m.get("name"), m.get("hp")) for m in st["team"]], flush=True)
    print("medicine:", (st.get("bag") or {}).get("medicine"), flush=True)
    print("money:", st.get("money"), flush=True)
    print("save:", p.act({"type": "save_game"}, "Save after healing.").get("ok"), flush=True)


if __name__ == "__main__":
    main()
