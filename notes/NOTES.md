# HeartGold Run Notes

Last updated: 2026-12-16 10:45 (play time 2:08)

## Status
- Location: Route 32 Pokémon Center (healed, saved).
- Badges: 1 / 8 (Zephyr Badge). Money: 6098.
- Player: BOND (boy). Rival: SILVER.
- In-game clock: morning. Gastly only appears at night (20:00–03:59).
- In-game saved. Backup (not in git):
  `evidence/saves/heartgold-us-2026-12-16-route32.dsv`
- State proof (badge 1): `evidence/2026-12-16-badge1-state.json`
- Screenshot: `evidence/screenshots/2026-12-16-violet-city.png`

## Team
- CROCONAW Lv20, 57/57 HP, Water (lead). Evolved from Totodile at Lv18.
  Moves: Scratch (35/35), Bite (25/25), Water Gun (21/25), Scary Face (10/10).
- BELLSPROUT Lv3, 16/16 HP, Grass/Poison. Moves: Vine Whip (15/15).
- GEODUDE Lv8, 24/24 HP, Rock/Ground. Moves: Tackle (27/35), Defense Curl (40/40),
  Mud Sport (15/15), Rock Polish (20/20). Caught in Union Cave 1F.
  Training: only vs Rattata/Zubat. Never vs Bellsprout (4x grass) or
  Geodude/Sandshrew (Defense Curl stall) — Croconaw handles those.
- Egg (Togepi Egg from Elm's aide) — hatches by walking.
- Boxed in PC (Violet Center): 1 extra Bellsprout Lv3 (redundant).

## Bag
- Antidote x1
- Poké Ball x7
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
1. Farm spot: Union Cave 1F (warp:2 at 462,430, 1 tile from Route 32).
   Route 32 Center (warp:3 at 468,418) is 6 tiles away. Exit cave = warp:0.
2. Beat remaining Route 32 trainers: Fisherman Ralph (468,387), Bird Keeper Peter (468,433).
3. Union Cave → Route 33 → Azalea Town; heal at Azalea Center.
4. Kurt + Slowpoke Well (Team Rocket) → Bugsy (`badge_hive`, badge 2).
5. Later: Gastly at night in Sprout Tower (Water Gun to red, then Poké Ball).

## Rules from user
- No Potions bought. Heal at Pokémon Centers.
- Potion in battle only near death; otherwise Potions only between fights.
- Poké Balls only when the wild Pokémon is in the red zone (<=22% HP).
- After 2 failed Poké Balls, stop throwing — finish the wild with Scratch.
- Prefer typed attacks (Water Gun, Bite) over Scratch. Scratch = 0 damage on Ghosts.
- When learning moves: upgrade elemental attacks; skip Normal status like needed.
- Save often. Keep commands/scripts to about 1 minute.

## Game settings
- text_speed fast, battle_scene on, battle_style shift.

## Useful commands (from `pokemon-heartgold/`)
- State: `python3 -c 'import sys; sys.path.insert(0,"tools"); import playlib as p; print(p.state())'`
- MCP client: `python3 tools/mcp_client.py call get_state '{}'`
- App log: `evidence/app-2026-12-16.log`; app data: `~/.ai-plays-online/`
