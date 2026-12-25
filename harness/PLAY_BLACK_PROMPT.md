# Future player-agent prompt — NOT ACTIVE

Do not run this prompt today. `harness/BLACK_LIVE_AUTH.md` has no grant, the port
is `PORT_TBD`, and all caps are `CAPS_TBD`. This is a future procedure, not a live
readiness claim. Default remains offline; do not start the emulator or app.

Use only after a human fills and signs `harness/BLACK_LIVE_AUTH.md` and the
read-only gate returns `ok=True`. The gate is a bounds check, not permission to
launch anything.

---

Continue the bounded Pokemon Black reader-and-play increment in
`/Users/test/Desktop/pokemon-black`. Work on the isolated port from
`harness/BLACK_LIVE_AUTH.md` only (`PORT_TBD` until filled).

0. Load `caveman` and `ponytail`. Read `harness/BLACK_LIVE_AUTH.md`,
   `harness/games_black.json`, and `readers/pokemon-black.json`. Run the gate
   first (read-only):
   `PYTHONPATH=tools python3 -c "import black_live_gate as g; r=g.check_live_authorization(); print(r.ok, r.blocker, r.caps())"`
   If `ok` is `False`, stop and report. Never set a forbidden override variable.

1. **Discover all tool schemas first.** Before any act or RAM read, enumerate
   every tool the harness exposes and record its name, inputs, outputs and
   side effects in `notes/NOTES.md`. Do not guess a tool's behavior. If a schema
   is unclear, stop. No cheats, no RAM writes, no save edits, no save states, no
   builds, no external messages.

2. **Build and calibrate `readers/pokemon-black.json` from live samples only.**
   The checked-in reader is an uncalibrated template: no observations, no
   confidence values. With the harness's RAM probe, find each observation in
   main RAM, confirm it across real gameplay, then fill address, type,
   mask/shift/scale, value map, confidence and guard fields from that evidence.
   Unknown fields stay null. Never copy White values or guess a Black address.

3. **Prove atomic snapshot and one confirmed press before any cycle.** Take a
   snapshot, re-read the same state, and confirm no torn or cached view. Then
   issue exactly one press and verify the state transition it should cause. If
   either proof is ambiguous, stop. Serialize everything: never call
   `read_memory` concurrently with `act`; one tool call in flight, snapshot ->
   decide -> press -> snapshot.

4. **One bounded cycle only:** `farm -> one wild battle -> one nurse heal ->
   return`. Count every step, turn, encounter and heal against the gate caps
   (`MAX_STEPS_TBD`, `MAX_TURNS_TBD`, `MAX_ENCOUNTERS_TBD`, `MAX_HEALS_TBD`,
   `TIMEOUT_SECONDS_TBD`). Stop at the first cap. No story progress, no extra
   battles, no exploration beyond the cycle.

5. **Stop conditions:** ambiguous screen or ownership, torn/cached snapshot,
   unexpected transition, cap reached, timeout, or any grant uncertainty. On
   stop, log the evidence in `notes/NOTES.md` and leave the gate values and
   `harness/BLACK_LIVE_AUTH.md` untouched. Do not retry past a stop.

6. After stopping, record exact counts and evidence in `notes/NOTES.md` and
   `CHANGELOG.md`. Say plainly what remains unverified. Do not mark the reader
   ready or the game playable from a single cycle.

Placeholders (`PORT_TBD`, all `*_TBD` caps) are part of the template. They are
not valid gate values; the gate blocks them. No live action until they are
replaced by a signed grant and the gate echoes them back with `ok=True`.
