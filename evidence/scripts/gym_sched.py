"""Gym-leader rematch day plan (real clock = game clock).

05:58  Pryce number at Lake of Rage (06:00-10:00 window)
11:56  Whitney number at Goldenrod Dept Store 6F (12:00-16:00 window)
12:01  Loop: call Whitney -> fight at Saffron Fighting Dojo -> save -> repeat (window till 19:59)
       (optional) around 12:45 go get Brock's number at Diglett's Cave (12:00-15:00) if reachable
20:00  Loop: call Brock -> fight -> repeat (window till 03:59) until all level targets are met
"""
import sys, json, time, datetime
sys.path.insert(0, "tools"); sys.path.insert(0, "/tmp")
import gymlib as g, playlib as p

BROCK_TRY = False

def log(*a):
    print("%s %s" % (datetime.datetime.now().strftime("%H:%M:%S"), " ".join(str(x) for x in a)), flush=True)

def now_min():
    t = datetime.datetime.now(); return t.hour * 60 + t.minute

def wait_until(h, m):
    tgt = h * 60 + m
    while True:
        d = tgt * 60 - (datetime.datetime.now().hour * 3600 + datetime.datetime.now().minute * 60 + datetime.datetime.now().second)
        if d <= 0:
            return
        if d > 120:
            log("waiting %dh%02dm until %02d:%02d" % (d // 3600, (d % 3600) // 60, h, m))
            time.sleep(min(d - 90, 600) if d > 150 else d)
        else:
            time.sleep(max(1, d))

def save():
    r = p.act({"type": "save_game"}, "Save.")
    return r.get("ok")

def ensure_city(city):
    s = g.settle2(log=log)
    m = str((s.get("position") or {}).get("map") or "")
    if "(" in m:
        g.goto(m.split(" (")[0], log=log)
        s = g.settle2(log=log); m = str((s.get("position") or {}).get("map") or "")
    if city.lower() in m.lower():
        return True
    return g.fly_to(city, log=log)

def task_number(leader, where, city, map_hint, window_min=12):
    """Meet <leader> at <where> and get the phone number."""
    log("== TASK %s number" % leader)
    s = g.settle2(log=log)
    if map_hint not in str((s.get("position") or {}).get("map") or ""):
        ensure_city(city)
        g.goto(where, log=log)
    t0 = time.time()
    while time.time() - t0 < window_min * 60:
        s = g.settle2(log=log)
        m = str((s.get("position") or {}).get("map") or "")
        if map_hint not in m:
            log("  not at %s (%s), going again" % (where, m))
            g.goto(where, log=log)
            s = g.st()
            if map_hint not in str((s.get("position") or {}).get("map") or ""):
                time.sleep(10); continue
        pid, desc = g.find_person(leader)
        if pid:
            log("  FOUND:", desc)
            g.goto(pid, log=log)
            msgs = []
            g.talk(pid, log=log, msgs_out=msgs, yesno="yes")
            log("  dialog:", json.dumps(msgs)[-1000:])
            log("  save:", save(), "| team:", g.team())
            return True
        time.sleep(8)
    log("  %s NOT found" % leader)
    return False

def task_pryce_number():
    return task_number("Pryce", "Lake of Rage", "Lake of Rage", "Lake of Rage", 12)

def task_whitney_number():
    return task_number("Whitney", "Goldenrod Department Store 6F", "Goldenrod City", "Department Store 6F", 15)

def task_brock_number():
    """Brock stands at the Route 2 (north) entrance of Diglett's Cave, 12:00-15:00."""
    log("== TASK brock number")
    ensure_city("Viridian City")
    t0 = time.time()
    ok = False
    while time.time() - t0 < 300:
        s = g.settle2(log=log)
        if "Diglett" in str((s.get("position") or {}).get("map") or ""):
            ok = True; break
        r = p.act({"type": "go_to", "target": "Diglett's Cave", "accept_one_way": True}, "Go to Diglett's Cave.")
        e = r.get("error") or {}
        if not r.get("ok") and e.get("code") != "INTERRUPTED":
            log("  go err:", json.dumps(e)[:200]); break
        s = g.st(); log("  pos:", g.pos(s) if s.get("position") else g.kind(s))
    if not ok:
        log("  could not reach Diglett's Cave"); return False
    s = g.settle2(log=log)
    log("  at:", g.pos(s), "| interact:", json.dumps(g.interact_targets(s))[:400])
    pid, desc = g.find_person("Brock")
    if not pid:
        log("  Brock not here"); return False
    log("  FOUND:", desc)
    g.goto(pid, log=log)
    msgs = []
    g.talk(pid, log=log, msgs_out=msgs, yesno="yes")
    log("  dialog:", json.dumps(msgs)[-900:])
    log("  save:", save())
    return True

def call_and_fight(leader):
    s = g.settle2(log=log)
    ld = g.pick_lead(s)
    if ld:
        g.lead_order(ld, log=log)
    msgs = []
    ok = g.phone_call(leader, log=log, agree=True, msgs_out=msgs)
    log("  call %s: %s | tail: %s" % (leader, ok, json.dumps(msgs)[-500:]))
    if not ok:
        return "call_failed"
    s = g.settle2(log=log)
    if "Fighting Dojo" not in str((s.get("position") or {}).get("map") or ""):
        ensure_city("Saffron City")
        try:
            g.heal_center("Saffron Pokecenter 1F", log=log)
        except Exception as e:
            log("  heal exc:", repr(e)[:120])
        if "Fighting Dojo" not in str((g.st().get("position") or {}).get("map") or ""):
            g.goto("Fighting Dojo", log=log)
    s = g.settle2(log=log)
    pid, desc = g.find_person(leader)
    if not pid:
        log("  %s not at dojo | people: %s" % (leader, json.dumps(g.interact_targets(s))[:300]))
        return "not_at_dojo"
    log("  dojo:", desc)
    g.goto(pid, log=log)
    t0 = time.time()
    msgs2 = []
    g.talk(pid, log=log, msgs_out=msgs2, yesno="yes")
    s = g.st()
    log("  AFTER FIGHT (%.0fs) kind=%s team=%s money=%s targets=%s" % (
        time.time() - t0, g.kind(s), g.team(s), s.get("money"), g.targets_left(s)))
    save()
    return "done"

def loop_leader(leader, until_h, until_m, max_cycles=120, brock_hook=None):
    fails = 0; n = 0
    while True:
        if now_min() >= until_h * 60 + until_m:
            log("  time up for %s" % leader); break
        s = g.settle2(log=log)
        left = g.targets_left(s)
        if not left:
            log("  ALL TARGETS DONE:", g.team(s)); break
        if n >= max_cycles:
            break
        if brock_hook and not brock_hook.get("done") and now_min() >= 12 * 60 + 40:
            brock_hook["done"] = True
            try:
                task_brock_number()
            except Exception as e:
                log("  EXC brock:", repr(e)[:200])
            ensure_city("Saffron City")
            g.goto("Fighting Dojo", log=log)
            s = g.settle2(log=log)
        n += 1
        log("== %s FIGHT #%d | targets: %s | team: %s" % (leader, n, left, g.team(s)))
        try:
            res = call_and_fight(leader)
        except Exception as e:
            log("  EXC fight:", repr(e)[:200]); res = "exc"
        log("  result:", res)
        if res == "done":
            fails = 0
        else:
            fails += 1
            if fails >= 3:
                log("  too many failures for %s" % leader); break
            time.sleep(15)

def main():
    log("SCHED START | team:", g.team(), "| targets:", g.targets_left())
    wait_until(5, 58)
    try:
        task_pryce_number()
    except Exception as e:
        log("EXC pryce:", repr(e)[:300])
    wait_until(11, 56)
    try:
        task_whitney_number()
    except Exception as e:
        log("EXC whitney_number:", repr(e)[:300])
    wait_until(12, 1)
    try:
        loop_leader("Whitney", 19, 35, brock_hook={"done": not BROCK_TRY} if BROCK_TRY else None)
    except Exception as e:
        log("EXC whitney loop:", repr(e)[:300])
    s = g.st()
    if g.targets_left(s):
        wait_until(20, 0)
        try:
            loop_leader("Brock", 3, 40)
        except Exception as e:
            log("EXC brock loop:", repr(e)[:300])
    log("SCHED END | team:", g.team(), "| targets:", g.targets_left())

if __name__ == "__main__":
    main()
