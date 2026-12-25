# Black live authorization — TEMPLATE ONLY

**NO GRANT EXISTS.** This file is a blank template. Nothing here authorizes an
emulator launch, a port connection, a RAM read, or a button press. Do not treat it
as a live-readiness claim. The gate in `tools/black_live_gate.py` stays closed
until every value below is filled explicitly; even then this template is not a
signature and not permission. Port placeholders are `PORT_TBD`, caps are
`CAPS_TBD`.

The gate is read-only and fail-closed. Missing, zero, negative, non-integer,
conflicting, or override-tainted values return `BLOCKED`. No environment variable
named `WHITE_LIVE_AUTHORIZED` (or any similar override) can grant access.

## 1. Isolated port

`BLACK_LIVE_PORT=PORT_TBD`

A dedicated Black-only port. Never `3333` (main), `3334` (Zelda), or `3335`
(White live). The gate rejects all three and any non-integer. `PORT_TBD` is
unparseable, so it blocks by design.

## 2. Serialization acknowledgment

`BLACK_LIVE_SERIALIZATION_ACK=never-read-memory-concurrent-with-act`

Exact token required. Rule: **never call `read_memory` (or any RAM read)
concurrently with `act`.** One tool call in flight at a time. Sequence only:
snapshot -> decide -> one press -> snapshot. No parallel readers, no background
probes, no overlapping snapshots.

## 3. Caps (all required, positive integers)

| Variable | Fill in | Meaning |
| --- | --- | --- |
| `BLACK_LIVE_MAX_STEPS` | `CAPS_TBD` | total button presses |
| `BLACK_LIVE_MAX_TURNS` | `CAPS_TBD` | decision turns |
| `BLACK_LIVE_MAX_ENCOUNTERS` | `CAPS_TBD` | wild encounters |
| `BLACK_LIVE_MAX_HEALS` | `CAPS_TBD` | nurse heals |
| `BLACK_LIVE_TIMEOUT_SECONDS` | `CAPS_TBD` | wall-clock limit |

## 4. Stop conditions

`BLACK_LIVE_STOP_ON_AMBIGUOUS=true` (gate requires `true`)

Stop immediately, with no retry, on: ambiguous screen or ownership, torn or
cached snapshot, unexpected state transition, any cap reached, any tool schema
that is not yet understood, or any grant uncertainty. Stopping is not a failure;
continuing past an ambiguity is.

## 5. Scope

One bounded cycle only:

`farm -> one wild battle -> one nurse heal -> return`

No exploration beyond it, no story progress, no extra battles, no PC/bag
management, no other game. If a step cannot be completed inside the caps, stop.

## 6. Grant block (must stay blank until a human signs)

- Signed by: ______________________
- Date: ______________________
- Approved port: ______________________
- Approved caps: ______________________

Blank signatures mean no grant. `tools/black_live_gate.py` may return
`ok=True` only as a read-only decision that these explicit values were supplied;
it does not grant permission and does not open a port. Do not start the emulator
or use a live port on the strength of this template.
