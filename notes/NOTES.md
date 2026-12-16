# HeartGold Run Notes

Last updated: 2026-12-16 02:19 (game time 0:09)

## Status
- Location: Cherrygrove City, north edge (550,385), at the Route 30 entrance.
- Badges: 0 / 8 (Johto). Money: 3000. Play time: 0:09.
- Player: BOND (boy). Rival: red-haired boy.
- In-game saved. Backup (not in git):
  `evidence/saves/heartgold-us-2026-12-16-cherrygrove.dsv`
  sha256 `3c252aab8128ad9768d121fbbff7247d0a42d53d8e5e4e21ac303f67c6000224`
- Screenshot: `evidence/screenshots/2026-12-16-cherrygrove-map-card.png`

## Team
- TOTODILE Lv6, 22/22 HP, Water. EXP 183, 53 to next level.
  Moves: Scratch (30/35), Leer (30/30), Water Gun (25/25).
  Stats Lv6: HP 22, Atk 13, Def 11, SpA 11, SpD 12, Spe 11.

## Bag
- Potion x4 (5 from the lab aide, 1 used)

## Key items / unlocks
- Bag, Trainer Card, save (Mom).
- Pokégear + Professor Elm's number (registered at the town exit).
- Map Card (Guide Gent tour in Cherrygrove City).

## Story steps done (walkthrough chapter 1 of 12)
talk_to_mom, leave_house, meet_elm, choose_starter, lab_aide, leave_lab, pokegear,
leave_new_bark, guide_gent, map_card.

## Next steps (walkthrough order)
1. North on Route 30 to Mr. Pokémon's house → get the Mystery Egg (`mr_pokemon`).
2. Back south through Cherrygrove City → rival battle (`rival_cherrygrove`).
3. New Bark Town: deliver the egg to Elm (`return_egg`).
4. Route 29 again: catching tutorial (`catching_tutorial`).
5. Routes 30/31 north, Violet City, Sprout Tower (`sprout_tower`).
6. Violet Gym: Falkner (`badge_zephyr`) = badge 1.

## Game settings
- text_speed fast, battle_scene on, battle_style shift.

## Useful commands (from `pokemon-heartgold/`)
- State: `python3 -c 'import sys; sys.path.insert(0,"tools"); import playlib as p; print(p.state())'`
- MCP client: `python3 tools/mcp_client.py call get_state '{}'`
- App log: `evidence/app-2026-12-16.log`; app data: `~/.ai-plays-online/`
