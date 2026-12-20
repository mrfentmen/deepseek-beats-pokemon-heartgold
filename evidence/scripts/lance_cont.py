import sys, json, time
sys.path.insert(0, "tools"); sys.path.insert(0, "/tmp")
import playlib as p, bot, candy2

t0 = time.time()


def log(*a):
    print("%.0fs" % (time.time() - t0), *a, flush=True)


def state():
    return p.call("get_state", {"detail": "full"})


def kind(st):
    return (st.get("screen") or {}).get("kind")


def hp_frac(mon):
    try:
        c, m = [int(x) for x in str(mon.get("hp", "0/1")).split("/")]
        return c, m
    except Exception:
        return 0, 1


def battle_loop2(max_turns=90, verbose=True, **kwargs):
    blocked = []
    turns = 0
    while turns < max_turns:
        st = p.state()
        if kind(st) != "battle_command":
            return st
        me, foes = bot.battle_info(st)
        if not me or not foes:
            return st
        foe = foes[0]
        moves = [m for m in bot.parse_moves(me) if m["id"] not in blocked and m["pp"] > 0]
        mv, sc = bot.choose_move(me, foe, moves=moves)
        if verbose:
            log("  %s %s vs %s %s (turn %d)" % (me.get("name"), me.get("hp"), foe.get("name"), foe.get("hp"), turns + 1))
        team = st.get("team") or []
        best_alt, best_sc = None, 0.02
        for t in team:
            if t.get("id") == me.get("id"):
                continue
            c, m = hp_frac(t)
            if c <= 0 or c * 10 < m * 4:
                continue
            m2, s2 = bot.choose_move(t, foe, moves=bot.parse_moves(t))
            if s2 > best_sc:
                best_alt, best_sc = t, s2
        want_switch = False
        if sc <= 0.02:
            want_switch = best_alt is not None and best_sc > 0.02
        elif sc < 120 and best_alt is not None and best_sc >= 120 and best_sc > sc * 1.5:
            want_switch = True
        if want_switch:
            r = p.act({"type": "switch", "pokemon": best_alt["id"]}, "Switch to %s." % best_alt.get("name"))
            log("  switch ->", best_alt.get("name"), r.get("ok"), str(r.get("detail") or r.get("error"))[:80])
            turns += 1
            continue
        if not mv:
            mv = {"id": "move:165", "name": "Struggle"}
        r = p.act({"type": "attack", "move": mv["id"]}, "Use %s." % mv.get("name"))
        msgs = r.get("messages_since_last_call") or []
        if verbose:
            for x in msgs[-6:]:
                print("      ", str(x)[:110])
            if not r.get("ok"):
                print("      ERR:", json.dumps(r.get("error"), ensure_ascii=False)[:200])
        if any("useless" in str(x) for x in msgs):
            blocked.append(mv["id"])
        if not r.get("ok"):
            err = r.get("error")
            if isinstance(err, dict) and err.get("code") == "NOT_AVAILABLE":
                blocked.append(mv["id"])
                continue
        turns += 1
    return p.state()


bot.battle_loop = battle_loop2

while time.time() - t0 < 470:
    st = state()
    k = kind(st)
    log("screen=%s" % k)
    if k == "overworld":
        break
    if k == "battle_command":
        st = battle_loop2(verbose=True, max_turns=90)
    else:
        st, _ = bot.settle(verbose=True, max_steps=220)

st = state()
log("FINAL screen:", kind(st), "| pos:", st.get("position"))
log("team:", [(m.get("name"), m.get("level"), m.get("hp")) for m in (st.get("team") or []) if isinstance(m, dict)])
log("money:", st.get("money"))
if kind(st) == "overworld":
    r = p.act({"type": "save_game"}, "Save.")
    log("save:", r.get("ok"))
