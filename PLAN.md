# Pokémon HeartGold — AI Challenge Plan

Goal: beat Pokémon HeartGold (USA) from a new game. Enter the Hall of Fame.
Keep proof so the run can be published.

## Tools (installed)

- Java 21 (Temurin JRE 21.0.13.1, x64) in `tools/java/`.
- Harness: `ai-plays-online` 1.0.1 (fork of `kotlinds/ai-plays-pokemon`).
  GitHub: https://github.com/SamurAI-Official/ai-plays-online
  It runs the DS emulator (DeSmuME core), reads the game state, and gives me
  tools over a local server: `http://localhost:3333/mcp`.
- Data folder used by the app: `~/.ai-plays-online/` (cores, saves, runs).

## What I need from you

- Your own HeartGold (USA) ROM dump (`.nds`). Put it anywhere and tell me the path.
  I will copy it to `rom/` and record its SHA-256 hash.
- You do not need to install anything.

## Session files (keep these current)

- `CHANGELOG.md` — status + history. Read first in every new chat. Add an entry at
  the top and update "Current status" after every session or big step.
- `CONTINUE_PROMPT.md` — prompt to paste into a new chat.
- `notes/NOTES.md` — in-game notes (team, places, badges, next goal).

## Rules I will follow (for honest proof)

- No cheats. No RAM edits. No save edits. Only buttons and the harness tools.
- No external help during battles. No save-state rewinds to win a battle.
  (In-game saves only; the app's own run logs stay untouched.)
- I use only the game state the harness gives me.
- Everything is logged: app run logs, my notes, screenshots, save backups.

## Phases

### Phase 1 — Setup (done)
- Pull Java 21 + app. Check checksums. Write launcher and plan.

### Phase 2 — Start the game (needs your ROM)
- Copy ROM to `rom/heartgold-us.nds`. Hash it.
- Run `./run.sh rom/heartgold-us.nds`.
- First launch downloads the DeSmuME core.
- Check the MCP server is up. Start a new game, pick a starter (Totodile).

### Phase 3 — Play loop
- Each turn: `get_state` -> decide -> `act` -> check result.
- Save in-game often. Back up the `.sav` after each badge.
- Keep `notes/NOTES.md` current (places, team, badges, goals) so play can
  continue after context loss.

### Phase 4 — Johto (8 badges)
Order: Falkner (Violet) -> Bugsy (Azalea) -> Whitney (Goldenrod) ->
Morty (Ecruteak) -> Chuck (Cianwood) -> Jasmine (Olivine) -> Pryce (Mahogany)
-> Clair (Blackthorn).
- Build a small team: starter, a Ground/Rock mon, an Ice move for Clair.

### Phase 5 — League
- Victory Road -> Elite Four (Will, Koga, Bruno, Karen) -> Champion Lance.
- Enter the Hall of Fame and let the credits finish.

### Phase 6 — Proof pack
- `evidence/`: ROM hash, app + Java versions, milestone log, screenshots of
  badges and Hall of Fame, final save backup, copy of run logs.
- Short result write-up for publishing.

## Stretch goal (ask user later)
- Kanto badges and Red. Not needed to "beat the game".
