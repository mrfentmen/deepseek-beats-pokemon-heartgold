#!/usr/bin/env python3
"""Walk to a map target (map name) through wild encounters. Args: target [deadline_seconds]"""
import json
import sys
import time

sys.path.insert(0, "tools")
import bot
import playlib as p

TARGET = sys.argv[1] if len(sys.argv) > 1 else "Route 30"
DEADLINE = float(sys.argv[2]) if len(sys.argv) > 2 else 3600
START = time.time()


def log(*a):
    print("%7.0fs" % (time.time() - START), *a, flush=True)


def state_full():
    return p.call("get_state", {"detail": "full"})


def kind(s):
    return (s.get("screen") or {}).get("kind", "")


while time.time() - START < DEADLINE:
    try:
        s = state_full()
        if kind(s) != "overworld":
            bot.settle(verbose=False, max_steps=120)
            s = state_full()
        if kind(s) != "overworld":
            log("STUCK", kind(s), json.dumps(s.get("screen"))[:150])
            time.sleep(2)
            continue
        m = str((s.get("position") or {}).get("map") or "")
        pos = s.get("position") or {}
        if TARGET in m:
            log("ARRIVED", m, pos.get("x"), pos.get("y"))
            break
        log("at", m, pos.get("x"), pos.get("y"))
        r = p.act({"type": "go_to", "target": TARGET}, f"Walk to {TARGET}.")
        err = r.get("error") or {}
        if r.get("ok"):
            log("  go_to ok", json.dumps(r.get("detail"))[:120])
        elif err.get("code") == "INTERRUPTED":
            log("  interrupted:", str(err.get("message"))[:100])
        else:
            log("  go_to err:", json.dumps(err)[:150])
            time.sleep(1)
    except Exception as e:  # noqa: BLE001
        log("EXC", repr(e)[:150])
        time.sleep(1)
s = state_full()
log("END", json.dumps(s.get("position"))[:120], kind(s))
