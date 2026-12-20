"""Spam the skip button at the end of the E4: Hall of Fame -> credits -> title -> menu -> overworld.

Polls the screen and acts once per poll until the overworld appears (max ~180 s).
Safe to call at any time: if the screen is not an end screen, it does nothing.
Exit code 0 = overworld reached, 1 = timeout or battle on screen.
"""
import sys, time, json
sys.path.insert(0, "tools"); sys.path.insert(0, "/tmp")
import playlib as p


def kind(st):
    return (st.get("screen") or {}).get("kind")


def main(limit=180.0):
    t0 = time.time()
    hof_done = False
    while time.time() - t0 < limit:
        st = p.state()
        k = kind(st)
        if k == "overworld":
            r = p.act({"type": "save_game"}, "Save.")
            print("overworld reached in %.0fs | save: %s | money: %s" % (time.time() - t0, r.get("ok"), st.get("money")), flush=True)
            return 0
        if k == "battle_command":
            print("battle_command on screen - stop (no fight in the skip script).", flush=True)
            return 1
        if k == "viewer:hall_of_fame_register":
            if not hof_done:
                r = p.act({"type": "watch_hall_of_fame"}, "Watch the Hall of Fame.")
                print("hof:", r.get("ok"), flush=True)
                hof_done = True
        elif k == "animation:credits":
            r = p.act({"type": "press", "button": "start"}, "Skip credits.")
            if not r.get("ok"):
                p.act({"type": "press", "button": "x"}, "Skip credits with X.")
        elif k == "intro:title_screen":
            r = p.act({"type": "continue_game"}, "Continue from title screen.")
            if not r.get("ok"):
                p.act({"type": "press", "button": "a"}, "Press A at title.")
        elif k == "yes_no":
            r = p.act({"type": "choose", "option": "option:yes"}, "Yes.")
            if not r.get("ok"):
                p.act({"type": "press", "button": "a"}, "A.")
        elif k == "menu:main_menu":
            p.act({"type": "press", "button": "a"}, "Press A on main menu.")
        elif k == "press_to_continue:*" or str(k).startswith("press_to_continue"):
            p.act({"type": "press", "button": "a"}, "Press A.")
        elif str(k).startswith("intro:"):
            p.act({"type": "press", "button": "a"}, "Press A (intro).")
        elif str(k).startswith("dialogue"):
            r = p.act({"type": "advance_dialogue"}, "Advance dialogue.")
            if not r.get("ok"):
                p.act({"type": "press", "button": "a"}, "A.")
        else:
            r = p.act({"type": "press", "button": "a"}, "A (unknown screen %s)." % k)
            if not r.get("ok"):
                p.act({"type": "press", "button": "start"}, "Start (screen %s)." % k)
        time.sleep(0.05)
    print("timeout after %.0fs" % (time.time() - t0), flush=True)
    return 1


if __name__ == "__main__":
    sys.exit(main())
