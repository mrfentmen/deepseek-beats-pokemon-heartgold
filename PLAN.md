# Pokémon Black (IRBO) — Offline Port Plan

Goal: port the offline Pokémon White reader tooling to Pokémon Black (IRBO) using
only local files, and leave the result verifiably offline. This is not a live play
run and not a HeartGold or White challenge.

## Ground truth

- `rom/black.nds` — IRBO, 268,435,456 bytes, SHA-1
  `26ad0b9967aa279c4a266ee69f52b9b2332399a5`. Read-only.
- `rom/white.nds` — IRAO, reference source ROM for the port. Read-only.
- Local decomp records and sibling White decoder sources supply the addresses
  and facts; every port claim is checked against them by offline tests.

## Rules (honest offline work)

- Offline only. No emulator, controller, live RAM, ports, network, external
  messages, builds, cron or game start. Local files and Python stdlib only.
- No cheats, no RAM writes, no save edits, no save states. Nothing writes to a ROM
  or save.
- Automation stays disabled. `run.sh` is launch-blocked with no environment
  override; the block is removed only with fresh, explicit, bounded live
  authorization on a separate Black port.
- No legacy OCR or controller paths, and no rejected prototypes. Anything
  unverified is reported as a finding, not carried forward.

## What is built

- `tools/g5version.py` — read-only header game-code detection (IRBO/BLACK,
  IRAO/WHITE, else UNKNOWN).
- `tools/g5blackdata.py` — Black fact tables checked against the real ROM.
- `tools/g5blackmap.py` — read-only White → Black address map checked against
  local decomp records and White sources.
- `readers/pokemon-black.json` — empty, uncalibrated reader schema. No values are
  invented; live calibration is required before any field is filled.
- `harness/games_black.json` — static, untested offline profile.
- `tools/test_00_offline.py` — local offline bootstrap with the same hard blocks
  as White (MCP `_post`, urllib, DNS, listeners, socket connect/send/recv) and the
  same "every test module imports `test_00_offline` first" guard, unchanged.
- Five offline test modules covering version detection, Black data, the address
  map, the reader schema, and an adversarial read-only port review.
- `run.sh` — read-only Black ROM gate then unconditional `BLACK_LAUNCH_BLOCKED`.

## Phases

### Phase 1 — Offline port (done)
- Real Black ROM in place and identified as IRBO.
- Ported data and address map; both verified offline against local ground truth.
- Wrote the empty reader schema; no invented observations or confidence values.

### Phase 2 — Offline guard (done)
- Local `test_00_offline.py` copy with White-identical hard blocks and import-order
  guard. Every test module imports it before any project module.
- `run.sh` changed from a HeartGold launcher to a launch-blocked Black launcher
  with a read-only ROM gate and no environment override.

### Phase 3 — Offline verification (current)
- `py_compile` on changed Python files.
- `PYTHONPATH=tools python3 -m unittest -v tools.test_00_offline`.
- No full discovery, no live paths.

### Phase 4 — Live calibration (blocked)
- Requires fresh, explicit, bounded authorization on a separate Black port.
- Re-verify harness, jar and ROM first. Fill `readers/pokemon-black.json` only
  from observed RAM during real gameplay. Until then it stays empty.

## Legacy files

`CHANGELOG.md`, `notes/NOTES.md` and `evidence/app-2026-12-16*.log` are old
HeartGold/White artifacts. They are not authoritative for the Black port.
