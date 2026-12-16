# HeartGold Run Notes

Last updated: 2026-12-16 12:05 (play time 2:40)

## Status
- Location: Azalea Town Pokémon Center (healed, saved).
- Badges: 2 / 8 (Zephyr, Hive). Money: 10082.
- Player: BOND (boy). Rival: SILVER.
- In-game clock: morning. Gastly only appears at night (20:00–03:59).
- In-game saved. Backup (not in git):
  `evidence/saves/heartgold-us-2026-12-16-badge2.dsv`
- State proof (badge 2): `evidence/2026-12-16-badge2-state.json`
  (badge 1: `evidence/2026-12-16-badge1-state.json`)
- Screenshot: `evidence/screenshots/2026-12-16-violet-city.png`

## Team
- CROCONAW Lv23, 64/64 HP, Water (lead). Evolved from Totodile at Lv18.
  Moves: Scratch, Bite, Water Gun, Ice Fang.
  (Learned Ice Fang at Lv21 — Scary Face was replaced by the auto rule.)
- BELLSPROUT Lv6, 22/22 HP, Grass/Poison. Moves: Vine Whip.
- GEODUDE Lv9, 26/26 HP, Rock/Ground. Moves: Tackle, Defense Curl, Mud Sport,
  Rock Polish. Caught in Union Cave 1F.
  Training: only vs Rattata/Zubat. Never vs Bellsprout (4x grass) or
  Geodude/Sandshrew (Defense Curl stall) — Croconaw handles those.
- Egg (Togepi Egg from Elm's aide) — hatches by walking.
- Boxed in PC (Violet Center): 1 extra Bellsprout Lv3 (redundant).

## Bag
- Antidote x1
- Poké Ball x4, Fast Ball x1
- Miracle Seed x1 (Grass power +20%)
- TM51 Roost, TM70 Flash, TM89 U-turn

## Key items / unlocks
- Bag, Trainer Card, save (Mom saves some prize money).
- Pokégear (Elm, Oak, Joey, Kurt), Map Card, Apricorn Box, Vs. Recorder.
- Pokédex. Zephyr Badge, Hive Badge (2/8).

## Story steps done (walkthrough chapters 1–2)
talk_to_mom, leave_house, meet_elm, choose_starter, lab_aide, leave_lab, pokegear,
leave_new_bark, guide_gent, map_card, mr_pokemon, elm_call, rival_cherrygrove,
return_egg, catching_tutorial, sprout_tower, badge_zephyr, togepi_egg, route_32,
union_cave, azalea_scene, kurt_house, slowpoke_well, proton, azalea_gym, badge_hive.

## Next steps (walkthrough order)
1. Ilex Forest gatehouse (warp:0/1 at 392,462) → Farfetch'd puzzle → HM01 Cut.
2. Rival battle at Ilex exit → Route 34 → Goldenrod; heal.
3. Radio Tower quiz → Radio Card; Goldenrod Gym → Whitney (badge 3).
4. Later: Gastly at night in Sprout Tower (Water Gun to red, then Poké Ball).

## Farm spots
- Union Cave 1F (warp:2 at 462,430 area, near Route 32).
- Route 32 Center warp:3 at 468,418 (heal + save).

## Rules from user
- No Potions bought. Heal at Pokémon Centers.
- Potion in battle only near death; otherwise Potions only between fights.
- Poké Balls only when the wild Pokémon is in the red zone (<=22% HP).
- After 2 failed Poké Balls, stop throwing — finish the wild with Scratch.
- Prefer typed attacks (Water Gun, Bite) over Scratch. Scratch = 0 damage on Ghosts.
- Ice Fang on Bug/Flying foes (Ledyba, Scyther).
- When learning moves: upgrade elemental attacks; skip Normal status like needed.
- Save often. Keep commands/scripts to about 1 minute.

## Game settings
- text_speed fast, battle_scene off (faster battles), battle_style shift.
- Harness fast-forward is an app-window key/button, not an MCP action: Bond cannot
  toggle it; the user can turn it on in the app window.

## Useful commands (from `pokemon-heartgold/`)
- State: `python3 -c 'import sys; sys.path.insert(0,"tools"); import playlib as p; print(p.state())'`
- MCP client: `python3 tools/mcp_client.py call get_state '{}'`
- App log: `evidence/app-2026-12-16.log`; app data: `~/.ai-plays-online/`
