#!/usr/bin/env python3
"""Walk to a map target in the background, handling wild battles.

Usage: python3 -u tools/_walkto.py "<map name>" [budget_seconds]
Logs "ARRIVED <map>" when the current map name contains the target.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot  # noqa: E402
import playlib as p  # noqa: E402

target = sys.argv[1]
budget = float(sys.argv[2]) if len(sys.argv) > 2 else 3600.0
t0 = time.time()


def log(*a):
    print("%.0fs" % (time.time() - t0), *a, flush=True)


while time.time() - t0 < budget:
    try:
        s = p.call("get_state", {"detail": "full"})
    except Exception as e:
        log("state EXC", repr(e)[:90])
        time.sleep(1)
        continue
    kind = (s.get("screen") or {}).get("kind")
    if kind != "overworld":
        try:
            bot.settle(verbose=False, max_steps=120)
        except Exception as e:
            log("settle EXC", repr(e)[:90])
            time.sleep(1)
        continue
    pos = s.get("position") or {}
    m = str(pos.get("map") or "")
    log("at", m, pos.get("x"), pos.get("y"))
    if target in m:
        log("ARRIVED", target)
        break
    try:
        r = p.act({"type": "go_to", "target": target, "accept_one_way": True},
                  "Walk to %s." % target)
        log("go_to:", r.get("ok"), json.dumps(r.get("detail"))[:90],
            json.dumps(r.get("error"))[:90])
    except Exception as e:
        log("go_to EXC", repr(e)[:90])
        time.sleep(1)
