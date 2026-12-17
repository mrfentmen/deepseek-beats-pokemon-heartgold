# HeartGold Challenge — Changelog

Read this file first in any new chat. It says where we are and what comes next.

**Rule: after every work session or big step, add an entry at the TOP of the log and
update "Current status" below.** Keep it short: date, done, next. The in-game notes
(team, places, badges, goals) live in `notes/NOTES.md`.

## Current status (updated 2026-12-17, after Rising Badge + Ho-Oh)

- **Phase:** 4 of 6 — playing. Walkthrough chapter 8 of 12 (8/8 Johto badges, Ho-Oh caught, Victory Road crossed to the Pokémon League; farming to Lv45+ before the Elite Four).
- **ROM:** `rom/heartgold-us.nds` — Pokémon HeartGold (USA), code `IPKE`,
  134,217,728 bytes (128 MiB),
  sha256 `65f02a56842b75aa92d775d56d657a56fe3fa993550b04dc20704ab82d760105`.
  Not in git.
- **Tools:** Java 21 in `tools/java/`; app `tools/app/ai-plays-online-1.0.1-universal.jar`;
  helpers `tools/mcp_client.py`, `tools/playlib.py`. App runs in background
  (`pgrep -fl ai-plays-online`), MCP on `http://127.0.0.1:3333/mcp`.
  App log: `evidence/app-2026-12-16.log`.
- **Game:** player BOND (boy), rival SILVER. FERALIGATR Lv58 177/177 (Surf, Waterfall,
  Whirlpool, Ice Fang); WEEPINBELL Lv35 93/93; TOGETIC Lv43 110/110 (Fly);
  GRAVELER Lv35 85/85 (Strength); HO-OH Lv45 164/164. Exp. Share on the trainee.
  Bag: Rare Candy x4, PP Up x2, Ether, Full Restore, Full Heal x2, HP Up, Pecha x3,
  Oran x3, Poké Ball x4, Ultra Ball x2, Fast Ball x1; key items incl. Rainbow Wing,
  Clear Bell, Apricorn Box. 8 badges (Zephyr, Hive, Plain, Fog, Storm, Mineral,
  Glacier, Rising); play time 33:14+.
  Location: Victory Road 3F / Pokémon League entrance (nurse + shop + PC; saved there).
  Backup: `evidence/saves/heartgold-us-2026-12-16-glacier7.dsv` (not in git).
  State proof: `evidence/2026-12-16-badge2-state.json` (badge 1: `…-badge1-state.json`).
  Screenshot: `evidence/screenshots/2026-12-16-violet-city.png`.
- **Story steps done:** talk_to_mom, leave_house, meet_elm, choose_starter, lab_aide,
  leave_lab, pokegear, leave_new_bark, guide_gent, map_card, mr_pokemon, elm_call,
  rival_cherrygrove, return_egg, catching_tutorial, sprout_tower, badge_zephyr,
  togepi_egg, route_32, union_cave, azalea_scene, kurt_house, slowpoke_well, proton,
  azalea_gym, badge_hive, rival_ilex, ilex_forest, farfetchd_puzzle, hm_cut, kimono_girl,
  route_34, togepi_hatch, radio_card, goldenrod_gym, badge_plain, squirtbottle,
  sudowoodo, route_37, ecruteak, burned_tower, rival_burned_tower, badge_fog, hm_surf,
  dance_theater_grunt, route_38, route_39, olivine, cianwood, cianwood_gym, badge_storm,
  hm_fly, secret_potion, lighthouse_cure, olivine_gym, badge_mineral, lake_of_rage,
  red_gyarados, rocket_hq, slowpoketail_password, murkrow_door, electrode_room,
  mahogany_gym, badge_glacier.
- **Next step:** farm Victory Road to Lv45+ (Weepinbell, Graveler, Togetic), get 2 more
  Rare Candies (6+), use 1 on each Pokémon, then Elite Four (Will, Koga, Bruno, Karen,
  Lance) → Kanto (8 gyms) → Master Ball #2 + Lugia.
- **Rules from user:** no Potions bought; heal at Pokémon Centers; Potion in battle
  only near death; Poké Balls only when the wild is in the red zone; after 2 failed
  Poké Balls finish the wild with Scratch; prefer typed attacks (Water Gun, Bite)
  over Scratch; never forget an attack move to learn a new one (only status moves
  are replaced) — one exception: Scratch → Surf (HM03) at Lv34;
  Ice Fang vs Bug/Flying foes; keep scripts short; save often.
- **Open question for user:** none.

## Files

| File | What it is |
|---|---|
| `README.md` | Public repo front page |
| `PLAN.md` | The whole plan, rules, phases |
| `CONTINUE_PROMPT.md` | Prompt to paste into a new chat to continue |
| `CHANGELOG.md` | This file — status + history |
| `notes/NOTES.md` | In-game notes: team, places, badges, next goal |
| `evidence/` | Proof: logs, screenshots, save backups, result |
| `run.sh` | Starts the app: `./run.sh rom/heartgold-us.nds` |
| `tools/mcp_client.py` | Tiny MCP client (Python stdlib) |
| `tools/playlib.py` | Play helpers: state, act, screenshot |
| `tools/bot.py` | Play helper: move choice, battles, walking, catching, farming |
| `rom/heartgold-us.nds` | User's HeartGold USA dump |
| `tools/` | Local Java 21 + app jar |

App data folder (outside project): `~/.ai-plays-online/` — cores, saves, run logs.

## Log (newest first)

### 2026-12-17 — Rising Badge (8/8), Ho-Oh, Victory Road, Rival SILVER
- Ice Path → Blackthorn City → Dragon's Den quiz (ALLY, STRATEGY, ANYONE, LOVE, BOTH) →
  **Rising Badge (8/8 Johto)** after Clair (Weepinbell beat her Gyarados).
- Kimono Girls (Ecruteak Dance Theater) all 5 beaten → **Clear Bell**; Bell Tower 1F→10F
  → Roof → **HO-OH Lv45 caught with Master Ball #1**.
- Route 27 (Rare Candy, Destiny Knot) → Tohjo Falls (Waterfall) → Route 26 (trainers) →
  Pokémon League gate → Victory Road 1F → 2F → 3F.
- Victory Road items: 2F Ultra Ball, Full Restore, HP Up; 3F **Rare Candy** (now 4).
  Rival SILVER beaten on 3F (Meganium, Magneton, Haunter, Kadabra, Golbat, Sneasel) → +$2560.
- Indigo Plateau: Pokémon League entrance has a **nurse, shop and PC** (heal + save).
- Options: text speed fast, battle scene off. Farming Victory Road wilds to Lv45+
  (Exp. Share on the lowest trainee; Feraligatr leads).

### 2026-12-16 — Glacier Badge (7/8), Lake of Rage, Team Rocket HQ
- Route 42 → Mahogany Town; healed + saved. Route 43 → Lake of Rage: **Red Gyarados**
  beaten (Surf ×3 + Twister), Lance gave **Red Scale**, asked for help with the
  Mahogany Souvenir Shop.
- Rocket HQ (shop warp:1 → B1F): 2 ambush pairs, 4 grunts; B2F warps → B3F; grunts →
  passwords **SLOWPOKETAIL** + **RATICATETAIL**; gate at (23,15) opened; Executive
  Petrel beaten (Zubat, Koffing, Raticate). Murkrow scene "Hail Giovanni" opened the
  double doors at (29,22) on B2F; Ariana + Grunt double battle with Lance's Dragonite
  (Arbok, Murkrow, Gloom, Drowzee, Grimer) → +$2960.
- 3 Electrodes in the left room (21,12 / 21,14 / 21,16) fainted: Surf ×1 (OHKO) each
  for the first two, then Surf ran out of PP (0/15) → Water Gun ×2 on the third.
  FERALIGATR → Lv42. Lance finished the other room; radio signal stopped.
- Healed + saved at Mahogany Center (play time 11:35; backup `…-hqdone.dsv`).
- Mahogany Gym (ice-block puzzle; go_to pushes the blocks): Room 1 → Room 2 (Skier
  Diana: Jynx, one Surf) → Leader Room (Boarder Gerardo: Shellder, Cloyster, Seel;
  Skier Jill: Dewgong, Rest → woke and fainted; Boarder Deandre skipped) → **Pryce**:
  Seel (Hail + Rest), Piloswine (crit Surf), Dewgong → **Glacier Badge (7/8)**, TM07
  Hail. FERALIGATR Lv43, ¥51461.
- Healed + saved at Mahogany Center (play time 11:45).
  Backup: `evidence/saves/heartgold-us-2026-12-16-glacier7.dsv` (not in git).

### 2026-12-16 — Storm Badge, Mineral Badge, Fly (6/8)
- Cianwood Gym winch puzzle: sign:0 (winch) at 10,2 on the top platform → "turn it?" YES →
  waterfall stops → talk to Chuck. Primeape falls to Surf; POLIWRATH has Water Absorb
  (Surf is useless and heals it): Ice Fang/Bite instead. Two tries were lost by picking
  Surf (soft reset to the Cianwood Center in-game save, which also restarts the
  waterfall → turn the winch again). Win: Ice Fang froze Poliwrath → **Storm Badge (5/8)**,
  TM01 Focus Punch. `bot.py` fix: a move the game calls "useless" is blocked for that
  battle.
- Chuck's wife outside the gym → **HM02 Fly**. Pharmacy → **SecretPotion**.
- Surf back Route 41 → Route 40 → Olivine City. Lighthouse 1F→2F→3F→4F→5F→Light Room:
  talked to Jasmine (YES) → SecretPotion → Ampharos cured, Jasmine went back to the gym.
- Olivine Gym: two hint NPCs (gentleman 3,23; man in sunglasses 9,25), girl scene at
  (6,15) lets you pass, Jasmine: Surf one-shot both Magnemite and Steelix →
  **Mineral Badge (6/8)**, TM23 Iron Tail. FERALIGATR Lv39. Money ¥37169.
- Healed + saved at Olivine Center (play time 10:56).
  Backup: `evidence/saves/heartgold-us-2026-12-16-olivine6-mineral.dsv` (not in git).

### 2026-12-16 — Plain Badge, Fog Badge, Surf, Olivine City (4/8)
- Goldenrod: Radio Tower quiz → Radio Card; Gym trainers + Whitney beaten with
  FERALIGATR Lv30 (Water Gun) → **Plain Badge (3/8)**, TM45 Attract. Had to leave and
  re-enter the gym and talk to Whitney again for the badge.
- Goldenrod Flower Shop → SquirtBottle; Route 36 Sudowoodo watered (tree gone, Route 37
  open); Route 37 trainers → Ecruteak City; healed + saved.
- Burned Tower: Eusine + Morty scene; rival SILVER (2nd battle: Gastly, Bayleef,
  Magnemite, Zubat) beaten; fell to B1F; stepping on (20,17) started the beasts scene
  → Raikou, Entei, Suicune fled; Morty went back to the gym.
- Ecruteak Gym: Mediums Georgina, Grace, Edith, Martha beaten; Leader Morty beaten
  with Bite (Gengar: Sucker Punch + Sitrus Berry, then 2 Bites) → **Fog Badge (4/8)**,
  TM30 Shadow Ball. FERALIGATR Lv34.
- Ecruteak Dance Theater: Rocket Grunt beaten → old man gave **HM03 Surf**; taught Surf
  to FERALIGATR (forgot Scratch: Scratch 40 BP → Surf 95 BP STAB).
- Route 38 (no battles needed) + Route 39 → Olivine City; town scene fired (Jasmine is
  at the Lighthouse). Healed + saved at Olivine Pokecenter (play time 7:04).
  Backup: `evidence/saves/heartgold-us-2026-12-16-fog.dsv`, `…-olivine.dsv` (not in git).

### 2026-12-16 — Rival beaten, Ilex Forest, HM01 Cut
- Rival SILVER (2nd battle): Gastly (Bite), Bayleef (Ice Fang freeze), Zubat → +$1152;
  Croconaw → Lv24. Bot rule fixed: a 4-attack set keeps its moves (no attack is
  forgotten for a new move). Earlier the auto-rule dropped Ice Fang for Flail → soft
  reset to the Azalea Center save (in-game) and redid the battle the right way.
- Ilex Forest: Farfetch'd herding solved (step on a twig → it faces the noise → talk
  from the tile behind it). HM01 Cut from the charcoal boy → taught to BELLSPROUT
  (free slot); cut the small tree. Kimono Girl walked out of the forest.
- Harness app restarted to test fast-forward; game continued from the save.
  Save backups: `…-cut.dsv`, `…-ilex.dsv` (not in git).

### 2026-12-16 — Hive Badge: Bugsy beaten (2/8); double-battle loop fixed
- Azalea Gym: Bug Catcher Benny, Al, Josh and Twins Amy & Mimi beaten. Twins are a
  2-vs-2 battle: Ice Fang on Ledyba, Water Gun on Spinarak; Bellsprout → Lv6.
- Leader Bugsy: Ice Fang x2 on Scyther (crit; Sitrus Berry), Water Gun on Metapod and
  Kakuna → **Hive Badge (2/8)**, TM89 U-turn, money ¥10082. Croconaw → Lv23.
- `bot.py` fixes: double-battle attack now passes a `target` (foe_left/foe_right);
  `battle_info` reads `screen.choosing` so the right ally moves; a failed action stops
  the loop instead of retrying.
- Game options: text speed fast, battle scene OFF (faster battles), battle style shift.
- Healed + saved at Azalea Center (play time 2:40). Backup:
  `evidence/saves/heartgold-us-2026-12-16-badge2.dsv`. Proof:
  `evidence/2026-12-16-badge2-state.json`.

### 2026-12-16 — Azalea Town, Slowpoke Well cleared (Team Rocket beaten)
- Union Cave on the way: Hiker Russel ($256) and Poké Maniac Larry ($704) beaten;
  Route 33 → Azalea Town. CROCONAW hit Lv21 + Lv22 and learned Ice Fang
  (Scary Face replaced by the auto rule: it drops status moves).
- Azalea: Kurt scene at the well → Kurt's house → Slowpoke Well B1F: 3 Team Rocket
  grunts + Executive Proton beaten (Zubat fall to Ice Fang; Rattata/Ekans/Koffing to
  Water Gun). Got Kurt's number + 1 Fast Ball.
- Healed + saved at Azalea Center. Money ¥8048, play time 2:28.
  Backup: `evidence/saves/heartgold-us-2026-12-16-well.dsv` (not in git).

### 2026-12-16 — Farm continued: Geodude Lv9; healed + saved
- Union Cave 1F (beside Route 32 Center): Geodude Lv8 → Lv9 (26 HP), Croconaw Lv20.
  Lost 3 Poké Balls to the Onix attempt (4 left).
- Healed + saved at Route 32 Center, play time 2:14, money ¥6098.
  Backup: `evidence/saves/heartgold-us-2026-12-16-farm2.dsv` (not in git).

### 2026-12-16 — Onix attempt: 2 balls failed, Scratch finished it (user rule)
- Wild Onix Lv6 (21 HP): Scratch x2 → 8 HP, Scratch → 1 HP (red). Threw 2 Poké Balls,
  both broke free. User: stop after 2 failed balls, finish with Scratch → Onix fainted
  (92 EXP for Croconaw). 4 Poké Balls left.

### 2026-12-16 — Training camp near Route 32 Center (Union Cave 1F)
- Per user: farm the team before Team Rocket / Bugsy, stay near the Route 32 Center.
- Farmed in Union Cave 1F (right beside the Center): Croconaw Lv18 → Lv20 (57 HP);
  Geodude Lv6 → Lv8 (24 HP, learned Rock Polish). Bellsprout still Lv3.
- Training rule: Geodude only fights Rattata/Zubat (Croconaw one-shots the rest;
  wild Geodude/Sandshrew stall with Defense Curl, wild Bellsprout hits Geodude 4x).
- Healed + saved at Route 32 Center. Play time 2:08, money ¥6098.
  Backup: `evidence/saves/heartgold-us-2026-12-16-farm.dsv` (not in git).

### 2026-12-16 — Totodile evolved into Croconaw; GEODUDE caught in Union Cave
- Beat Youngster Gordon ($160; Bite beat Wooper because Water Absorb blocked Water Gun)
  and Camper Roland ($128). Totodile evolved into CROCONAW at Lv18 (52 HP).
- Caught GEODUDE Lv6 in Union Cave 1F: Scratch x3 to 4/20 HP (red) → Poké Ball.
  Party: Croconaw Lv18, Bellsprout Lv3, Geodude Lv6, Egg. 7 Poké Balls left.
- Healed + saved at Route 32 Pokécenter. User: capture another Pokémon, then farm
  the team before the next badge / Team Rocket.

### 2026-12-16 — Route 32: Togepi Egg, Miracle Seed, 4 trainers beaten, healed at Route 32 Center
- Got the Togepi Egg from Elm's aide in the Violet Mart (party: Totodile, Bellsprout, Egg).
- Route 32 opened. Middle-aged man gave Miracle Seed.
- Beat Youngster Albert ($72, Totodile → Lv17), Picnicker Liz ($128, got her phone
  number), Fisherman Henry ($256), Fisherman Justin ($120). Money ¥5870.
- Mareep hunt: Totodile's Scratch KO'd a Lv6 Mareep (too strong). Tried weakening with
  Bellsprout's Vine Whip — only 1–3 damage, and Static paralyzed it. Ran (4th try).
  User: skip Mareep for now, beat trainers and heal first.
- Healed + saved at Route 32 Pokécenter. Backup:
  `evidence/saves/heartgold-us-2026-12-16-route32.dsv` (not in git).

### 2026-12-16 — Sprout Tower cleared, Zephyr Badge (1/8)
- Beat the last sages (Neal $288, Troy $288, Jin $288) and Elder Li ($1200, TM70
  Flash). Silver cutscene at the top (he used an Escape Rope). Totodile Lv14 → Lv16;
  learned Bite at Lv13 (forgot Leer) and Scary Face at Lv15 (forgot Rage, per user).
- Gastly is night-only in Sprout Tower (day = 100% Rattata). Pokégear clock showed
  04:03 → no Gastly now; catch it later at night. Scratch does 0 damage to Gastly
  (Normal vs Ghost); plan: Water Gun down to red HP, then Poké Ball.
- Violet Gym: beat Bird Keeper Abe ($288) and Bird Keeper Rod. First try vs Falkner:
  Totodile fainted, Bellsprout fainted, blacked out, lost $128. Healed, rematch:
  Totodile Lv16 beat Pidgey + Pidgeotto → Zephyr Badge, TM51 Roost, $1560.
- Money ¥5366. Saved. Proof: `evidence/2026-12-16-badge1-state.json`, save backup
  `evidence/saves/heartgold-us-2026-12-16-badge1.dsv` (not in git).
- Next: Togepi Egg from Elm's aide in the Violet Mart → Route 32 → Mareep → trainers.

### 2026-12-16 — Route 30–32, Sprout Tower part 1, Bite learned; saved in Violet City
- Route 29/30: beat all Route 30 trainers (Youngster Joey $64, Youngster Mikey $48,
  Bug Catcher Don $48). Totodile grew to Lv10, Lv11.
- Route 31: caught 2 Bellsprout (both weakened to red HP first; 2 Poké Balls used).
  Boxed the extra Bellsprout (redundant); team = TOTODILE + BELLSPROUT.
- Violet City: Lyra gave Vs. Recorder at the gate; healed; bought 5 Poké Balls in
  the Mart (¥200 each). No Potions bought (user rule).
- Route 32: Elm's aide blocks the road until Zephyr Badge + Togepi Egg. Turned back.
- Sprout Tower: beat Sages Nico, Chow, Edmond, Jin ($144 + $144 + $144 + $288).
  Totodile Lv12 → Lv13, learned Bite (forgot Leer).
- Saved in Violet City Center, healed to full. Proof: new screenshot + save backup.
- New helpers in `tools/bot.py`; fixed switch/keep prompt and move-learning in settle.
- Next: Sages Neal and Troy, Elder Li, then Falkner.

### 2026-12-16 — Started the run: Totodile, Cherrygrove City, Map Card; pushed
- Named BOND (boy), passed intro; Mom gave Bag, Trainer Card, save; left house.
- Elm's lab: picked TOTODILE (Lv5) from the machine, kept the name TOTODILE;
  lab aide gave 5 Potions. Left lab (Lyra talk).
- Pokégear working; Elm registered his number at the town exit. Left New Bark Town.
- Route 29: two wild Rattata battles, won both. Totodile grew to Lv6 and learned
  Water Gun. Used 1 Potion (4 left).
- Cherrygrove City: Guide Gent tour, got Map Card. Saved. Screenshot and save
  backup in `evidence/`. Play time 0:09. 0 badges.
- Added `tools/playlib.py` (state/act/screenshot helpers). Pushed docs + progress
  to https://github.com/mrfentmen/deepseek-beats-pokemon-heartgold .
- Note: when the human presses keys in the app window, `act` returns HUMAN_DRIVING;
  the agent waits until the human stops.

### 2026-12-16 — First launch, MCP connected, new game started; public repo created
- Launched `./run.sh rom/heartgold-us.nds` (background). App downloaded the DeSmuME
  core and loaded "Pokémon HeartGold (TYPED)". MCP listening on `127.0.0.1:3333`.
- Wrote `tools/mcp_client.py` (Python stdlib MCP client). `init`, `get_state`,
  `act` work. Server reports `ai-plays-pokemon 0.2.0`; 4 tools: `get_state`, `act`,
  `lookup`, `screenshot`.
- Passed intro movie, title screen, NO INFO NEEDED, Professor Oak intro. Picked
  boy character. Next: name entry.
- One `act` got `HUMAN_DRIVING` (human was using the window); it cleared when the
  human stopped.
- Wrote `README.md`, `.gitignore`, created public repo
  https://github.com/mrfentmen/deepseek-beats-pokemon-heartgold . ROM, saves,
  Java and jar are ignored; only docs + client are pushed.

### 2026-12-16 — Changelog + prompt added; ROM received
- Added `CHANGELOG.md` and `CONTINUE_PROMPT.md`; added rule to update this file
  every session.
- User put HeartGold dump in `~/Downloads/Pokemon_ HeartGold Version.zip`.
- Extracted to `rom/heartgold-us.nds` (renamed from `Pokemon - HeartGold Version (USA).nds`).
- ROM check: 128 MiB, title `POKEMON HG`, code `IPKE`, sha256
  `65f02a56842b75aa92d775d56d657a56fe3fa993550b04dc20704ab82d760105`.
- Not launched yet. Next: first launch + new game.

### 2026-12-15 — Setup
- Chose HeartGold: no public AI win found on 2026-12-15 (checked aivgsames.com
  records and web search). Public AI wins found only for Red, Blue, Crystal, Gold,
  Emerald, FireRed and two hacks.
- Machine: macOS 12.7.6, Intel x86_64, 27 GB free, no Java.
- Installed Java 21 (Temurin 21.0.13.1 JRE x64) to `tools/java/`, checksum OK.
- Installed `ai-plays-online` 1.0.1 (fork of `kotlinds/ai-plays-pokemon`,
  https://github.com/SamurAI-Official/ai-plays-online) to `tools/app/`, checksum OK.
- Wrote `PLAN.md`, `run.sh`, `notes/NOTES.md`.
- Emulator core link checked (HTTP 200): app downloads it on first launch.
