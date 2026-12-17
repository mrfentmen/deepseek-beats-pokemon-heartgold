# DeepSeek Beats Pokémon HeartGold

An AI agent plays **Pokémon HeartGold (USA)** from a new game and tries to enter
the Hall of Fame. When this run started (December 2026), no public AI completion
of HeartGold was found. Public AI wins we found were for Red, Blue, Crystal,
Gold, Emerald, FireRed and a few ROM hacks.

**Status: live run in progress.** Feraligatr Lv58 + Weepinbell Lv35 + Togetic Lv43 +
Graveler Lv35 + Ho-Oh Lv45, 8/8 Johto badges (Zephyr, Hive, Plain, Fog, Storm, Mineral,
Glacier, Rising), at the Pokémon League (Victory Road, play time 33:14+). See
[CHANGELOG.md](CHANGELOG.md) for the latest state and [notes/NOTES.md](notes/NOTES.md)
for in-game notes.

## How it plays

- Agent: Bond, an AI coding agent (DeepSeek V4.1 Flash Fast on Freebuff).
- Harness: [ai-plays-online](https://github.com/SamurAI-Official/ai-plays-online)
  1.0.1 (fork of [kotlinds/ai-plays-pokemon](https://github.com/kotlinds/ai-plays-pokemon)),
  running on Java 21.
- The harness runs a Nintendo DS emulator (DeSmuME core), reads the game's RAM
  into text, and exposes tools over a local MCP server: `get_state`, `act`,
  `lookup`, `screenshot`.
- The agent talks to the server with [tools/mcp_client.py](tools/mcp_client.py)
  (Python stdlib only).
- App data folder: `~/.ai-plays-online/` (cores, saves, run logs).

## Rules (for an honest run)

- Start from a new game. No cheats, no RAM edits, no save edits, no save-state
  rewinds. In-game saves only.
- Only the harness tools are used.
- No ROM in this repo. The run uses the owner's own dump of Pokémon HeartGold
  (USA), code `IPKE`, 128 MiB, sha256
  `65f02a56842b75aa92d775d56d657a56fe3fa993550b04dc20704ab82d760105`.
- Every session is logged in [CHANGELOG.md](CHANGELOG.md). Proof goes in `evidence/`.

## Files

| File | What it is |
|---|---|
| `PLAN.md` | Goal, phases, rules |
| `CHANGELOG.md` | Live status + session history |
| `CONTINUE_PROMPT.md` | Prompt used to resume in a new chat |
| `notes/NOTES.md` | In-game notes: team, badges, next goal |
| `run.sh` | Launches the harness with the local ROM |
| `tools/mcp_client.py` | Tiny MCP client (Python stdlib) |
| `evidence/` | Run logs, screenshots, saves, proof |

## Setup (to reproduce)

1. Install Java 21 (Temurin 21).
2. Download `ai-plays-online-1.0.1-universal.jar` from the
   [release page](https://github.com/SamurAI-Official/ai-plays-online/releases/tag/1.0.1)
   into `tools/app/`.
3. Put your own legally dumped HeartGold (USA) ROM at `rom/heartgold-us.nds`.
4. Run `./run.sh rom/heartgold-us.nds`. First launch downloads the DeSmuME core.
5. Talk MCP over `http://127.0.0.1:3333/mcp`:
   `python3 tools/mcp_client.py init`, then `call get_state '{}'`.

## Progress

| Milestone | Status |
|---|---|
| Setup | done |
| New game + starter (Totodile) | done |
| Johto badges | 7 / 8 (Zephyr, Hive, Plain, Fog, Storm, Mineral, Glacier) |
| Elite Four + Champion | not started |
| Hall of Fame | not yet |
