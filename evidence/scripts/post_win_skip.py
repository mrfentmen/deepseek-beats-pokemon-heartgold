"""After beating Lance: advance dialogue -> Hall of Fame -> skip credits -> title -> overworld."""
import sys, json, time
sys.path.insert(0, "tools"); sys.path.insert(0, "/tmp")
import playlib as p, candy2, bot


def full():
    return p.call("get_state", {"detail": "full"})


def main():
    st = full()
    # 1) walk through dialogue / press-to-continue until the Hall of Fame screen
    for i in range(25):
        k = (st.get("screen") or {}).get("kind")
        if k == "viewer:hall_of_fame_register":
            break
        if k == "overworld":
            print("already overworld?", flush=True)
            break
        if k == "battle_command":
            bot.settle(verbose=False, max_steps=200)
        else:
            r = p.act({"type": "advance_dialogue"}, "Advance dialogue.")
            if not r.get("ok"):
                bot.settle(verbose=False, max_steps=80)
        st = full()
        print("  .", (st.get("screen") or {}).get("kind"), str((st.get("screen") or {}).get("text") or "")[:60], flush=True)
    if (st.get("screen") or {}).get("kind") == "viewer:hall_of_fame_register":
        r = p.act({"type": "watch_hall_of_fame"}, "Watch the Hall of Fame.")
        print("hof:", r.get("ok"), str(r.get("detail"))[:120], flush=True)
        st = full()
    # 2) credits -> THE END -> title -> main menu -> overworld
    for i in range(14):
        k = (st.get("screen") or {}).get("kind")
        if k == "overworld":
            break
        if k == "animation:credits":
            r = p.act({"type": "press", "button": "start"}, "Skip credits.")
        else:
            r = p.act({"type": "press", "button": "a"}, "Press A.")
        st = full()
        print("  ->", k, "=>", (st.get("screen") or {}).get("kind"), str(st.get("position"))[:70], flush=True)
    print("FINAL:", (st.get("screen") or {}).get("kind"), str(st.get("position"))[:90])
    print("team:", [(m["name"], m["level"], m["hp"]) for m in (st.get("team") or [])])
    print("money:", st.get("money"), "| play_time:", st.get("play_time"))
    print("save:", p.act({"type": "save_game"}, "Save.").get("ok"))


if __name__ == "__main__":
    main()
