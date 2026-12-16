# HeartGold Run Notes

Last updated: 2026-12-16 08:05

## Status
- Location: Violet City Pokémon Center, healed.
- Badges: 0 / 8 (Johto). Money: 2572. Play time: ~0:2x.
- Player: BOND (boy). Rival: SILVER.
- In-game saved. Backup (not in git):
  `evidence/saves/heartgold-us-2026-12-16-violet.dsv`
- Screenshot: `evidence/screenshots/2026-12-16-violet-city.png`

## Team
- TOTODILE Lv13, 36/36 HP, Water.
  Moves: Scratch (35/35), Bite (25/25), Water Gun (20/25), Rage (20/20).
- BELLSPROUT Lv3, 16/16 HP, Grass/Poison. Moves: Vine Whip (9/15).
- Boxed in PC (Violet Center): 1 extra Bellsprout Lv3 (redundant).

## Bag
- Potion x1, Antidote x1
- Poké Ball x8

## Key items / unlocks
- Bag, Trainer Card, save (Mom saves some prize money).
- Pokégear (Elm, Oak, Youngster Joey), Map Card, Apricorn Box, Vs. Recorder.
- Pokédex.

## Story steps done (walkthrough chapter 1 of 12)
talk_to_mom, leave_house, meet_elm, choose_starter, lab_aide, leave_lab, pokegear,
leave_new_bark, guide_gent, map_card, mr_pokemon, elm_call, rival_cherrygrove,
return_egg, catching_tutorial.

## Sprout Tower progress
- Beaten: Sage Nico (2F), Sage Edmond (2F), Sage Chow, Sage Jin (3F).
- Left: Sage Neal, Sage Troy (3F), Elder Li (top).

## Next steps (walkthrough order)
1. Sprout Tower: beat Sages Neal + Troy, then Elder Li (`sprout_tower`).
2. Heal at Violet Center; beat Falkner at Violet Gym (`badge_zephyr`) = badge 1.
3. Get Togepi Egg from Elm's aide in Violet Mart.
4. Route 32 opens (aide checks badge + egg) → catch Mareep (Electric).
5. Union Cave → Azalea Town → Slowpoke Well → Bugsy (`badge_hive`).

## Rules from user
- No Potions bought. Heal at Pokémon Centers.
- Potion in battle only near death (~22% or less); otherwise Potions only between fights.
- Poké Balls only when the wild Pokémon is in the red zone (<=22% HP).
- Prefer typed attacks (Water Gun, Bite) over Scratch.
- Save often. Keep commands/scripts to about 1 minute.

## Game settings
- text_speed fast, battle_scene on, battle_style shift.

## Useful commands (from `pokemon-heartgold/`)
- State: `python3 -c 'import sys; sys.path.insert(0,"tools"); import playlib as p; print(p.state())'`
- MCP client: `python3 tools/mcp_client.py call get_state '{}'`
- App log: `evidence/app-2026-12-16.log`; app data: `~/.ai-plays-online/`
