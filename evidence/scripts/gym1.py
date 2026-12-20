import sys, json, time
sys.path.insert(0, "tools"); sys.path.insert(0, "/tmp")
import bot, playlib as p, adv

def sf():
    return p.call("get_state", {"detail": "full"})

def gates(st):
    sh = (st.get("puzzle") or {}).get("shutters") or []
    return (bool(sh[0]["open"]) if len(sh) > 0 else True,
            bool(sh[1]["open"]) if len(sh) > 1 else True)

def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)

def check(sig):
    st, ok, last = bot.walk("sign:%d" % sig, verbose=False)
    if not ok:
        log("walk failed for sign:%d" % sig, json.dumps(last)[:150] if last else "")
        return None
    r = p.act({"type": "interact", "target": "sign:%d" % sig}, "Check the trash can.")
    msgs = r.get("messages_since_last_call") or []
    st2 = adv.adv()
    txt = " | ".join(str(m) for m in msgs)
    log("can sign:%d ->" % sig, txt[:200])
    return st2

# positions: sign 0..14 in 3 rows x 5 cols
def sig_at(row, col):
    return row * 5 + col

found = None
for attempt in range(30):
    st = sf()
    g0, g1 = gates(st)
    if g0 and g1:
        log("BOTH GATES OPEN"); break
    if g1:
        log("gate1 open but gate0 closed? weird"); break
    # scan for first switch
    if not g0:
        for sig in range(15):
            st2 = check(sig)
            if st2 is None:
                continue
            g0b, g1b = gates(st2)
            if g1b:
                log("BOTH OPEN via sign", sig); found = None; break
            if g0b:
                log("FIRST SWITCH at sign", sig); found = sig; break
        if found is None:
            if gates(sf()) == (True, True):
                break
            continue
    if found is not None:
        r0, c0 = divmod(found, 5)
        cands = []
        for dr, dc in ((0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)):
            rr, cc = r0+dr, c0+dc
            if 0 <= rr < 3 and 0 <= cc < 5:
                cands.append(sig_at(rr, cc))
        log("trying neighbours of sign", found, ":", cands)
        done = False
        for c in cands:
            st2 = check(c)
            if st2 is None:
                continue
            g0b, g1b = gates(st2)
            if g1b:
                log("SECOND SWITCH at sign", c, "- BOTH OPEN"); done = True; break
            if not g0b:
                log("wrong can sign", c, "- reset, rescanning"); break
        if done:
            break
        found = None
    else:
        break

st = sf()
log("END gates:", gates(st), "pos:", st.get("position"))
log("screen:", json.dumps(st.get("screen"))[:200])
