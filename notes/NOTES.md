# HeartGold Run Notes

Last updated: 2026-12-16 10:00

## Status
- Location: Route 32 Pokémon Center (healed, saved).
- Badges: 1 / 8 (Zephyr Badge). Money: 5870.
- Player: BOND (boy). Rival: SILVER.
- In-game clock: morning. Gastly only appears at night (20:00–03:59).
- In-game saved. Backup (not in git):
  `evidence/saves/heartgold-us-2026-12-16-route32.dsv`
- State proof (badge 1): `evidence/2026-12-16-badge1-state.json`
- Screenshot: `evidence/screenshots/2026-12-16-violet-city.png`

## Team
- TOTODILE Lv17, 45/45 HP, Water (lead).
  Moves: Scratch (35/35), Bite (25/25), Water Gun (22/25), Scary Face (10/10).
- BELLSPROUT Lv3, 16/16 HP, Grass/Poison. Moves: Vine Whip (15/15).
- Egg (Togepi Egg from Elm's aide) — hatches by walking.
- Boxed in PC (Violet Center): 1 extra Bellsprout Lv3 (redundant).

## Bag
- Antidote x1
- Poké Ball x8
- Miracle Seed x1 (Grass power +20%)
- TM51 Roost, TM70 Flash

## Key items / unlocks
- Bag, Trainer Card, save (Mom saves some prize money).
- Pokégear (Elm, Oak, Youngster Joey), Map Card, Apricorn Box, Vs. Recorder.
- Pokédex. Zephyr Badge (1/8).

## Story steps done (walkthrough chapters 1–2)
talk_to_mom, leave_house, meet_elm, choose_starter, lab_aide, leave_lab, pokegear,
leave_new_bark, guide_gent, map_card, mr_pokemon, elm_call, rival_cherrygrove,
return_egg, catching_tutorial, sprout_tower, badge_zephyr, togepi_egg, route_32.

## Next steps (walkthrough order)
1. Beat remaining Route 32 trainers: Fisherman Ralph (468,387), Camper Roland
   (452,385), Youngster Gordon (460,403), Bird Keeper Peter (468,433).
2. Union Cave → Route 33 → Azalea Town; heal at Azalea Center.
3. Kurt + Slowpoke Well (Team Rocket) → Bugsy (`badge_hive`, badge 2).
4. Later: Mareep was skipped (Scratch too strong, Vine Whip too weak). Gastly at
   night in Sprout Tower (Water Gun to red, then Poké Ball).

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
