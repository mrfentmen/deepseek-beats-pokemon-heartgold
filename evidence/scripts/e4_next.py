import sys, json, time
sys.path.insert(0, "~/Desktop/pokemon-heartgold/tools")
import playlib as p

def sf(): return p.call("get_state", {"detail": "full"})
def kind(st): return (st.get("screen") or {}).get("kind", "")

room = sys.argv[1]
r = p.act({"type": "go_to", "target": "warp:1"}, "Go to %s room." % room)
print("warp:", r.get("ok"), json.dumps(r.get("detail"))[:110], json.dumps(r.get("error"))[:90])
for i in range(12):
    st = sf()
    if room in json.dumps(st.get("position") or {}): break
    time.sleep(1)
print("pos:", json.dumps(st.get("position"))[:95])
r = p.act({"type": "go_to", "target": "person:0"}, "Walk to leader.")
print("go:", r.get("ok"), json.dumps(r.get("error"))[:90])
r = p.act({"type": "interact", "target": "person:0"}, "Talk.")
print("interact:", r.get("ok"))
for _ in range(40):
    st = sf(); k = kind(st)
    if k == "battle_command": break
    if k.startswith("dialogue"):
        r = p.act({"type": "advance_dialogue"}, "Next.")
        for m in (r.get("messages_since_last_call") or [])[-1:]: print("   ", str(m)[:130])
        continue
    if k == "yes_no":
        ids = [e.get("id") for e in ((st.get("screen") or {}).get("entries") or [])]
        p.act({"type": "choose", "entry": "option:yes" if "option:yes" in ids else ids[0]}, "Yes.")
        continue
    print("  kind:", k, json.dumps(st.get("screen"))[:140]); break
print("kind:", kind(st))
b = st.get("battle") or {}
print("battle:", json.dumps([(x.get("name"), x.get("level"), x.get("hp")) for x in (b.get("battlers") or [])])[:200])
