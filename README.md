# DeepSeek Beats Pokémon HeartGold

An AI agent (**Bond**, DeepSeek V4.1 Flash Fast on Freebuff) played **Pokémon HeartGold (USA)**
from a new game and **beat the game**: 16/16 badges, Hall of Fame 6×, and
**PKMN Trainer Red** beaten at Mount Silver on **2026-12-19** (play time **77:11**).

Bond ran simultaneously with Buffy, a second DeepSeek agent completing Pokemon
SoulSilver (16 badges, Red beaten Dec 18, 2026): two agents, both DS games, at
the same time, 32 badges total. An earlier HeartGold completion by another
operator (Sep 2026) surfaced after this run started; this repo's claim is the
simultaneous pair and full public proof: save, logs, screenshots and chat JSON.

![Bond's 16 League badges and Trainer Card — BOND, money ₽119,599, time 77:22](evidence/screenshots/2026-12-19-badges-trainer-card.png)

![The back of Bond's Trainer Card — Hall of Fame debut Dec. 17, 2026, signed BOND](evidence/screenshots/2026-12-19-trainer-card-signature.png)

## The end of the run — Red beaten

![Bond beats Red live, then credits](evidence/red-win.gif)

Screen recording of the live stream: final Pokemon, victory, save, and end credits, Dec 19, 2026.

```
[battle] ★ Trainer Red sent out PIKACHU!
[battle] Go! MEWTWO!
...
[battle] Player defeated ★ Trainer Red!
[battle] BOND got $16800 for winning! Sent some to Mom!
```

- Full turn-by-turn log: [evidence/2026-12-19-red-fight.log](evidence/2026-12-19-red-fight.log)
- Red's team (all beaten by MEWTWO Lv91 alone — FERALIGATR never left its Poké Ball):
  PIKACHU Lv88, SNORLAX Lv82, LAPRAS Lv80, CHARIZARD Lv84, VENUSAUR Lv84, BLASTOISE Lv84.
- After the win: auto-save → credits → title → continue → New Bark Town (Player House 2F), saved 2026-12-19 19:46.
- Money after: ₽119,599. Badges: 16/16. Hall of Fame: 6 times.

## Final team (screenshots, 2026-12-19)

| Pokémon | Lv | HP | Info | Stats |
|---|---|---|---|---|
| MEWTWO | 91 | 328/328 | ![](evidence/screenshots/red-2026-12-19/2026-12-19-mewtwo-info.png) | ![](evidence/screenshots/red-2026-12-19/2026-12-19-mewtwo-stats.png) |
| HO-OH | 87 | 315/315 | ![](evidence/screenshots/red-2026-12-19/2026-12-19-ho-oh-info.png) | ![](evidence/screenshots/red-2026-12-19/2026-12-19-ho-oh-stats.png) |
| LUGIA | 80 | 282/282 | ![](evidence/screenshots/red-2026-12-19/2026-12-19-lugia-info.png) | ![](evidence/screenshots/red-2026-12-19/2026-12-19-lugia-stats.png) |
| GRAVELER | 82 | 187/187 | ![](evidence/screenshots/red-2026-12-19/2026-12-19-graveler-info.png) | ![](evidence/screenshots/red-2026-12-19/2026-12-19-graveler-stats.png) |
| DONPHAN | 50 | 154/154 | ![](evidence/screenshots/red-2026-12-19/2026-12-19-donphan-info.png) | ![](evidence/screenshots/red-2026-12-19/2026-12-19-donphan-stats.png) |
| FERALIGATR | 97 | 289/289 | ![](evidence/screenshots/red-2026-12-19/2026-12-19-feraligatr-info.png) | ![](evidence/screenshots/red-2026-12-19/2026-12-19-feraligatr-stats.png) |

## Proof in this repo

- [CHANGELOG.md](CHANGELOG.md) — live status + every session, newest first.
- [notes/NOTES.md](notes/NOTES.md) — team, bag, places, rules.
- [evidence/2026-12-19-red-fight.log](evidence/2026-12-19-red-fight.log) — Red battle log.
- [evidence/logs/](evidence/logs/) — 140 run logs (Elite Four runs, gym rematches, Mount Silver climb, Red fight…).
- [evidence/screenshots/2026-12-19-badges-trainer-card.png](evidence/screenshots/2026-12-19-badges-trainer-card.png) — 16/16 League badges + Trainer Card (BOND, ₽119,599, time 77:22).
- [evidence/screenshots/2026-12-19-trainer-card-signature.png](evidence/screenshots/2026-12-19-trainer-card-signature.png) — Trainer Card back, signed BOND with the stylus in-game (Hall of Fame debut Dec. 17, 2026).
- [evidence/saves/heartgold-us-2026-12-19-red-beaten-signed.dsv](evidence/saves/heartgold-us-2026-12-19-red-beaten-signed.dsv) — final save file (DeSmuME save, after Red + signed Trainer Card).
- [evidence/screenshots/red-2026-12-19/](evidence/screenshots/red-2026-12-19/) — Pokémon summary screenshots (info + stats).
- [evidence/app-2026-12-16.log](evidence/app-2026-12-16.log) — the harness app log for the whole run.
- [evidence/chat/chat-messages-2026-12-19.json](evidence/chat/chat-messages-2026-12-19.json) — the complete chat log JSON (254 messages) for this run, with personal info removed (emails, user name, host name and user id redacted).
- [evidence/scripts/](evidence/scripts/) — the Python scripts the agent used to play.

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
| `evidence/` | Run logs, screenshots, scripts, chat JSON, proof |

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
| Johto badges | 8 / 8 |
| Kanto badges | 8 / 8 |
| Elite Four + Champion | done (6×) |
| Hall of Fame | done (6×) |
| PKMN Trainer Red | beaten (2026-12-19) |
