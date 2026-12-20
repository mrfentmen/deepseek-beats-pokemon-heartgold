import sys, time
sys.path.insert(0, "~/Desktop/pokemon-heartgold/tools")
import playlib as p

def adv(maxn=30, verbose=True):
    for i in range(maxn):
        st = p.call("get_state", {"detail": "full"})
        sc = st.get("screen") or {}
        k = sc.get("kind")
        if k == "dialogue:field":
            r = p.act({"type": "advance_dialogue"}, "Advance dialogue.")
            for m in (r.get("messages_since_last_call") or [])[-4:]:
                if verbose: print("  ", str(m)[:220])
            time.sleep(0.3)
            continue
        if k == "yes_no":
            print("YES_NO:", str(sc.get("text") or sc.get("dialogue") or sc)[:300])
            return st
        if k == "press_to_continue":
            r = p.act({"type": "press", "button": "A"}, "Press A.")
            time.sleep(0.2)
            continue
        return st
    return p.call("get_state", {"detail": "full"})

if __name__ == "__main__":
    st = adv()
    print("kind:", (st.get("screen") or {}).get("kind"))
    print("pos:", st.get("position"))
    print("exits:", str(st.get("exits"))[:600])
    print("people:", str(st.get("people"))[:500])
    print("people_off:", str(st.get("people_off_screen"))[:500])
