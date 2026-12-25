# Continue Prompt — Pokémon Black (IRBO) Offline Port

Paste into a new chat to continue offline work in `/Users/test/Desktop/pokemon-black`.

---

Continue the offline Pokémon Black (IRBO) reader port. Work in
`/Users/test/Desktop/pokemon-black`.

1. Load the `caveman` and `ponytail` skills first (see `AGENTS.md`).
2. Read `README.md` then `PLAN.md`. Pick up at the current phase in `PLAN.md`.
   Do not start over. `CHANGELOG.md`, `notes/NOTES.md` and
   `evidence/app-2026-12-16*.log` are legacy HeartGold/White artifacts, not current
   Black truth.
3. Offline only. No emulator, controller, live RAM, ports, network, external
   messages, cheats, RAM writes, save edits, save states, builds, cron or game
   start. No legacy OCR or controller paths. No rejected prototypes.
4. Keep automation disabled. `run.sh` must stay launch-blocked: read-only Black
   ROM gate via `tools/g5version.detect(rom/black.nds)`, then
   `BLACK_LAUNCH_BLOCKED`. No environment override may re-enable launch.
5. Keep `tools/test_00_offline.py` hard blocks intact (MCP `_post`, urllib, DNS,
   listeners, socket connect/send/recv) and keep the guard that every test module
   imports `test_00_offline` first. Do not add mock transports.
6. Verify changed Python with `python3 -m py_compile`, then run only
   `PYTHONPATH=tools python3 -m unittest -v tools.test_00_offline`. Do not run full
   discovery or any live path.
7. Live play needs fresh, explicit, bounded authorization on a separate Black port.
   Until then, fill no reader fields and enable no launch path.
8. When stopping, update `PLAN.md` phase status and tell me in one or two lines what
   changed and what is left.

---
