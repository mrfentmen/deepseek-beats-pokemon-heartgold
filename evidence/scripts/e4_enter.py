import sys, json, time
sys.path.insert(0, "~/Desktop/pokemon-heartgold/tools")
import playlib as p

def sf(): return p.call("get_state", {"detail": "full"})
def kind(st): return (st.get("screen") or {}).get("kind", "")

def pump(stop_kinds=("battle_command",)):
    for _ in range(60):
        st = sf(); k = kind(st)
        if k in stop_kinds: return st
        if k.startswith("dialogue"):
            r = p.act({"type": "advance_dialogue"}, "Next.")
            for m in (r.get("messages_since_last_call") or [])[-1:]: print("   ", str(m)[:140])
            continue
        if k == "yes_no":
            ids = [e.get("id") for e in ((st.get("screen") or {}).get("entries") or [])]
            p.act({"type": "choose", "entry": "option:yes" if "option:yes" in ids else ids[0]}, "Yes.")
            continue
        print("  kind:", k, json.dumps(st.get("screen"))[:160]); return st
    return sf()

st = sf()
print("start:", kind(st), json.dumps(st.get("position"))[:90])
r = p.act({"type": "go_to", "target": "person:8"}, "Walk to the attendant.")
print("go attendant:", r.get("ok"), json.dumps(r.get("error"))[:90])
r = p.act({"type": "interact", "target": "person:8"}, "Talk to the attendant.")
print("interact:", r.get("ok"))
st = pump(stop_kinds=("overworld",))
print("after talk:", kind(st))
r = p.act({"type": "go_to", "target": "warp:1"}, "Go through the door.")
print("warp:", r.get("ok"), json.dumps(r.get("detail"))[:120], json.dumps(r.get("error"))[:90])
for i in range(12):
    st = sf()
    if "Will Room" in json.dumps(st.get("position") or {}): break
    time.sleep(1)
print("pos:", json.dumps(st.get("position"))[:95], kind(st))
if "Will Room" in json.dumps(st.get("position") or {}):
    r = p.act({"type": "go_to", "target": "person:0"}, "Walk to Will.")
    print("go Will:", r.get("ok"), json.dumps(r.get("error"))[:90])
    r = p.act({"type": "interact", "target": "person:0"}, "Talk to Will.")
    print("interact:", r.get("ok"))
    st = pump()
    print("kind:", kind(st))
    b = st.get("battle") or {}
    print("battle:", json.dumps([(x.get("name"), x.get("level"), x.get("hp")) for x in (b.get("battlers") or [])])[:200])
