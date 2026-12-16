"""Small helpers for playing Pokémon HeartGold through the local MCP server.

Import from the project folder:
    import sys; sys.path.insert(0, "tools")
    import playlib as p
    st = p.state()
    r = p.act({"type": "go_to", "target": "exit:west"}, "Go west.")
"""
import base64
import json
import time

import mcp_client as m


def call(tool, args=None):
    res = m._with_session(
        lambda: m._rpc("tools/call", {"name": tool, "arguments": args or {}}, session=m._load_session())
    )
    txt = "\n".join(c.get("text", "") for c in res.get("content", []) if c.get("type") == "text")
    try:
        return json.loads(txt)
    except Exception:
        return {"raw": txt}


def state():
    return call("get_state", {})


def act(action, reasoning, then=None, note=None):
    args = {"action": action, "reasoning": reasoning}
    if then:
        args["then"] = then
    if note:
        args["note"] = note
    r = {}
    for _ in range(8):
        r = call("act", args)
        if not r.get("ok") and (r.get("error") or {}).get("code") == "HUMAN_DRIVING":
            time.sleep(4)
            continue
        return r
    return r


def screenshot(path):
    """Save the two-screen screenshot to path (PNG). Returns True on success."""
    res = m._with_session(
        lambda: m._rpc("tools/call", {"name": "screenshot", "arguments": {}}, session=m._load_session())
    )
    for c in res.get("content", []):
        if c.get("type") == "image" and c.get("data"):
            with open(path, "wb") as f:
                f.write(base64.b64decode(c["data"]))
            return True
    return False


def hp(mon):
    cur, mx = mon.get("hp", "0/1").split("/")
    return int(cur), int(mx)


def lead(st):
    team = st.get("team") or []
    return team[0] if team else None
