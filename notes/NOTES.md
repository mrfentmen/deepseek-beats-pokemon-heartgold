# HeartGold Run Notes

Last updated: 2026-12-16 04:25 (play time 1:19)

## Status
- Location: Violet City Pokémon Center (healed).
- Badges: 1 / 8 (Zephyr Badge). Money: 5366. Play time: 1:19.
- Player: BOND (boy). Rival: SILVER.
- In-game clock: ~04:03 (morning). Gastly only appears at night (20:00–03:59).
- In-game saved. Backup (not in git):
  `evidence/saves/heartgold-us-2026-12-16-badge1.dsv`
- State proof: `evidence/2026-12-16-badge1-state.json`
- Screenshot: `evidence/screenshots/2026-12-16-violet-city.png`

## Team
- TOTODILE Lv16, 42/42 HP, Water. EXP 2978, 142 to next level.
  Moves: Scratch (35/35), Bite (25/25), Water Gun (25/25), Scary Face (10/10).
- BELLSPROUT Lv3, 16/16 HP, Grass/Poison. Moves: Vine Whip (15/15).
- Boxed in PC (Violet Center): 1 extra Bellsprout Lv3 (redundant).

## Bag
- Antidote x1
- Poké Ball x8
- TM51 Roost, TM70 Flash

## Key items / unlocks
- Bag, Trainer Card, save (Mom saves some prize money).
- Pokégear (Elm, Oak, Youngster Joey), Map Card, Apricorn Box, Vs. Recorder.
- Pokédex. Zephyr Badge (1/8).

## Story steps done (walkthrough chapters 1–2)
talk_to_mom, leave_house, meet_elm, choose_starter, lab_aide, leave_lab, pokegear,
leave_new_bark, guide_gent, map_card, mr_pokemon, elm_call, rival_cherrygrove,
return_egg, catching_tutorial, sprout_tower, badge_zephyr.

## Next steps (walkthrough order)
1. Get Togepi Egg from Elm's aide in the Violet Mart (need a free party slot).
2. Route 32 opens (aide checks Zephyr Badge + egg). Catch Mareep (Electric).
3. Beat Route 32 trainers for money; Union Cave → Route 33 → Azalea Town.
4. Kurt + Slowpoke Well (Team Rocket) → Bugsy (`badge_hive`, badge 2).
5. Later: catch Gastly at night in Sprout Tower (Water Gun to red, then Poké Ball).

## Rules from user
- No Potions bought. Heal at Pokémon Centers.
- Potion in battle only near death; otherwise Potions only between fights.
- Poké Balls only when the wild Pokémon is in the red zone (<=22% HP).
- Prefer typed attacks (Water Gun, Bite) over Scratch. Scratch = 0 damage on Ghosts.
- When learning moves: upgrade elemental attacks; skip Normal status like needed.
- Save often. Keep commands/scripts to about 1 minute.

## Game settings
- text_speed fast, battle_scene on, battle_style shift.

## Useful commands (from `pokemon-heartgold/`)
- State: `python3 -c 'import sys; sys.path.insert(0,"tools"); import playlib as p; print(p.state())'`
- MCP client: `python3 tools/mcp_client.py call get_state '{}'`
- App log: `evidence/app-2026-12-16.log`; app data: `~/.ai-plays-online/`
