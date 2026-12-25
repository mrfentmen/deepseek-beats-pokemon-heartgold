# Offline Pokémon Black (IRBO) Reader Port

This repo is an **offline, read-only port of the Pokémon White tooling to Pokémon
Black (game code `IRBO`)**. It is not a live play harness and it is not a HeartGold
or White run. Nothing here starts an emulator, opens a port, reads live RAM, or
writes to a ROM or save.

The real Black ROM is `rom/black.nds` — IRBO, 268,435,456 bytes, SHA-1
`26ad0b9967aa279c4a266ee69f52b9b2332399a5`. `rom/white.nds` (IRAO) is kept only
as the reference source ROM for the port.

## What is built

| Path | What it is |
|---|---|
| `tools/g5version.py` | Read-only game-code detection from the NDS header: IRBO → BLACK, IRAO → WHITE. Missing/short/unreadable fails closed to UNKNOWN. |
| `tools/g5blackdata.py` | Black-version fact tables derived offline from `rom/black.nds` and the sibling White decoder data. |
| `tools/g5blackmap.py` | Read-only White → Black address map, checked against local decomp records. |
| `readers/pokemon-black.json` | Uncalibrated reader schema placeholder. `observations` and `progress` are empty; no address, confidence number or observation is asserted. |
| `harness/games_black.json` | Static offline Black harness profile. Marked "not tested"; no emulator validation. |
| `tools/test_00_offline.py` | First-imported offline bootstrap. Hard-blocks MCP `_post`, urllib, DNS, listeners and socket connect/send/recv; enforces that every test module imports it first. |
| `tools/test_g5version.py`, `test_g5blackdata.py`, `test_g5blackmap.py`, `test_g5blackreader.py`, `test_black_port_review.py` | Offline tests over local files only. |
| `run.sh` | Launch-blocked. Checks the Black ROM read-only, then exits `BLACK_LAUNCH_BLOCKED`. No environment variable re-enables launch. |

## Offline-only boundary

- No emulator, controller, live RAM, ports, network, external messages or game
  start. Offline tests only, over local files.
- No cheats, no RAM writes, no save edits, no save states. In-game saves are the
  only legitimate save path, and none are made here.
- Automation is disabled. `run.sh` blocks launch unconditionally; there is no
  environment override.
- No legacy OCR or controller paths from the White run are carried over, and no
  rejected prototypes are kept or revived. The Black reader is an empty schema
  until live calibration authorizes filling it.
- ROM access is read-only: `g5version.detect` reads 16 header bytes; the port
  tests open the ROM read-only to hash and decode it. Nothing writes back.

## Legacy files

`CHANGELOG.md`, `notes/NOTES.md`, `evidence/app-2026-12-16*.log` and the sibling
White harness are historical HeartGold/White artifacts. They describe past runs,
not current Black state. Do not treat them as current truth for this port.

## Live play

Live play is **not authorized here**. It needs fresh, explicit, bounded
authorization on a separate Black port, with the harness, jar and ROM re-verified
before any launch. Until that authorization exists, `run.sh` stays blocked and
no live path may be enabled.

## Verify (offline only)

```
python3 -m py_compile tools/test_00_offline.py
PYTHONPATH=tools python3 -m unittest -v tools.test_00_offline
```

Do not run full discovery or any live path from this repo.
