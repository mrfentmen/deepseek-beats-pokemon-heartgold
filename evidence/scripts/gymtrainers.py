import sys, json, time, re
sys.path.insert(0, "tools"); sys.path.insert(0, "/tmp")
import bot, playlib as p, adv

def sf():
    return p.call("get_state", {"detail": "full"})

def people_list(st):
    s = str(st.get("people")) + " " + str(st.get("people_off_screen"))
    return s

def not_beaten(st, pid):
    s = people_list(st)
    return ("person:%d" % pid) in s and "not beaten" in s.split("person:%d" % pid)[1][:80]

def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)

ids = [7, 6, 4, 5]
for pid in ids:
    for attempt in range(6):
        st = sf()
        k = (st.get("screen") or {}).get("kind")
        if k == "battle_command":
            st, _ = bot.settle(verbose=True, max_steps=250)
            continue
        if k != "overworld":
            st = adv.adv()
            continue
        if not not_beaten(st, pid):
            log("person:%d already beaten/skipped" % pid); break
        log("walking to person:%d" % pid)
        st, ok, last = bot.walk("person:%d" % pid, verbose=False)
        st = adv.adv()
        k = (st.get("screen") or {}).get("kind")
        if k == "battle_command":
            st, _ = bot.settle(verbose=True, max_steps=250)
            st = adv.adv()
        log("after walk ok=%s kind=%s pos=%s" % (ok, (st.get("screen") or {}).get("kind"), st.get("position")))
        if ok:
            # at trainer; try interact
            r = p.act({"type": "interact", "target": "person:%d" % pid}, "Talk to the trainer.")
            st = adv.adv()
            k = (st.get("screen") or {}).get("kind")
            log("interact ->", k)
            if k == "battle_command":
                st, _ = bot.settle(verbose=True, max_steps=250)
                st = adv.adv()
            break

st = sf()
log("END pos:", st.get("position"), "| people:", str(st.get("people"))[:200])
log("people_off:", str(st.get("people_off_screen"))[:400])
log("team:", [(m.get("name"), m.get("level"), m.get("hp")) for m in (st.get("team") or []) if isinstance(m, dict)])
