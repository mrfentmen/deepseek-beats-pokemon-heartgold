"""Small helper: walk to a go_to target with retries (settles wild/trainer battles)."""
import sys, json, time
sys.path.insert(0, "tools")
import bot, playlib as p

T0 = time.time()

def log(*a):
    print("%.0fs" % (time.time() - T0), *a, flush=True)

def settle(budget=90):
    t = time.time()
    while time.time() - t < budget:
        s = p.call("get_state", {"detail": "full"})
        if (s.get("screen") or {}).get("kind") == "overworld":
            return True
        s, k = bot.settle(verbose=False, max_steps=200, use_potion_at=0.35)
        if k == "overworld":
            return True
        log("settle ->", k)
        if k not in ("battle_command", "dialogue:field", "dialogue", "yes_no", "menu:multichoice"):
            try:
                r = p.act({"type": "advance_dialogue"}, "Next.")
                if not r.get("ok"):
                    break
            except Exception as e:
                log("settle err", str(e)[:80]); break
    return False

def goto(target, budget=110):
    t = time.time()
    while time.time() - t < budget:
        s = p.state()
        k = (s.get("screen") or {}).get("kind")
        if k != "overworld":
            settle()
            continue
        r = p.act({"type": "go_to", "target": target}, "Go to %s." % target)
        if r.get("ok"):
            return True
        settle()
    return False

def fly(dest):
    r = p.act({"type": "fly", "destination": dest}, "Fly to %s." % dest)
    return r.get("ok"), r.get("error")

def save():
    settle(30)
    r = p.act({"type": "save_game"}, "Save the game.")
    return r.get("ok")

def heal():
    settle(30)
    r = p.act({"type": "heal"}, "Heal the team.")
    settle(30)
    return r.get("ok")
