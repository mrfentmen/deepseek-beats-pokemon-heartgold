import sys, json, os, re
sys.path.insert(0, "tools"); sys.path.insert(0, "/tmp")
import playlib as p, candy2

MAPFILE = sys.argv[1] if len(sys.argv) > 1 else "/tmp/cc_map.json"
MAXIT = int(sys.argv[2]) if len(sys.argv) > 2 else 40

data = json.load(open(MAPFILE)) if os.path.exists(MAPFILE) else {"tiles": {}}
tiles = {tuple(map(int, k.split(","))): v for k, v in data["tiles"].items()}
bad = set(tuple(map(int, b.split(","))) for b in data.get("bad", []))
centers = [tuple(map(int, b.split(","))) for b in data.get("centers", [])]


def parse_origin(s):
    m = re.search(r"x (\d+)\.\.(\d+), y (\d+)\.\.(\d+)", s or "")
    return tuple(map(int, m.groups())) if m else None


def record(st):
    m = st.get("map") or []
    org = parse_origin(st.get("map_origin"))
    if not m or not org:
        return
    x0, x1, y0, y1 = org
    for line in m[1:]:
        toks = line.split()
        if len(toks) < 15:
            continue
        try:
            y = int(toks[0])
        except ValueError:
            continue
        for j, ch in enumerate(toks[1:16]):
            tiles[(x0 + j, y)] = ch


def save():
    json.dump({"tiles": {f"{k[0]},{k[1]}": v for k, v in tiles.items()},
               "bad": sorted(",".join(map(str, b)) for b in bad),
               "centers": [",".join(map(str, c)) for c in centers]}, open(MAPFILE, "w"))


for it in range(MAXIT):
    st = candy2.settle()
    pos = st.get("position") or {}
    if "Cerulean Cave" not in str(pos.get("map")):
        print("left cave:", pos); break
    sx, sy = pos["x"], pos["y"]
    if (sx, sy) not in centers:
        centers.append((sx, sy))
    record(p.call("get_state", {"detail": "full"}))

    def far_enough(t):
        return all(max(abs(t[0]-c[0]), abs(t[1]-c[1])) >= 5 for c in centers)

    cands = [(x, y) for (x, y), ch in tiles.items()
             if ch in ".E" and (x, y) not in bad and far_enough((x, y))]
    cands.sort(key=lambda t: abs(t[0]-sx) + abs(t[1]-sy))
    moved = False
    for (tx, ty) in cands[:25]:
        r = p.act({"type": "go_to", "x": tx, "y": ty}, f"Explore {tx},{ty}.")
        if r.get("ok"):
            record(p.call("get_state", {"detail": "full"}))
            candy2.settle()
            np_ = (p.state().get("position") or {})
            print(it, "->", np_.get("x"), np_.get("y"), "| tiles:", len(tiles), flush=True)
            moved = True
            break
        code = (r.get("error") or {}).get("code")
        if code == "INTERRUPTED":
            print(it, "battle going", tx, ty, flush=True)
            moved = True
            break
        elif code == "NOT_AVAILABLE":
            bad.add((tx, ty))
        else:
            print("err", code, str(r.get("error"))[:120]); moved = True; break
    if not moved:
        print("no move possible; tiles:", len(tiles)); break
    if it % 5 == 4:
        save()

save()
print("saved", len(tiles), "tiles")
