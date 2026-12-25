#!/usr/bin/env python3
"""Read-only Black-version (IRBO) facts extracted straight from rom/black.nds.

The existing Gen 5 decoders were written for White (IRAO).  This module uses
only their pure parsing functions (g5rom.narc/_Rom, g5encounters, g5graph,
g5items record/name decoders, gen5map.render); every byte it parses comes from
the Black image.  White-only gates such as g5items.load() and g5rom.load() are
not called, so no White data is copied or substituted.  Unsupported entries
stay BLOCKED with a blocker instead of getting a guessed value.

No emulator, controller, live RAM, save, save state, network, or mock
transport is used.  No game is started.
"""
import hashlib
import os
import struct
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)
BLACK_ROM = os.path.join(_REPO, "rom", "black.nds")
WHITE_ROM = os.path.join(_REPO, "rom", "white.nds")
# The shared decoders live in the sibling White repo; no copy is kept here.
_HELPERS = os.path.join(os.path.dirname(_REPO), "pokemon-white", "tools")
if _HELPERS not in sys.path:
    sys.path.insert(0, _HELPERS)

import gen5map  # noqa: E402
import g5encounters  # noqa: E402
import g5graph  # noqa: E402
import g5items  # noqa: E402
import g5rom  # noqa: E402

GAME_CODE = "IRBO"
ROM_SHA1 = "26ad0b9967aa279c4a266ee69f52b9b2332399a5"
ROM_SIZE = 0x10000000
ZONE_HEADER_SIZE = g5graph.ZONE_HEADER_SIZE
KEY_ZONES = (0, 6, 96, 113, 152)
SUPPORTED = "SUPPORTED"
BLOCKED = "BLOCKED"
ARCHIVES = {
    "headers": "a/0/1/2",
    "events": "a/1/2/5",
    "encounters": "a/1/2/6",
    "items": "a/0/2/4",
    "names": "a/0/0/2",
    "battle": "a/2/3/2",
}


def sha1(path=BLACK_ROM):
    """Hash the whole dump in chunks; never parse or write game bytes."""
    digest = hashlib.sha1()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def identity(path=BLACK_ROM):
    rom = g5rom._Rom(path)
    try:
        code = rom.game_code
    finally:
        rom.f.close()
    return {"path": path, "size": os.path.getsize(path),
            "sha1": sha1(path), "game_code": code}


def nitro_file(path, archive):
    """Read one NitroFS file by name from the FNT; no FAT id is assumed."""
    rom = g5rom._Rom(path)
    try:
        return rom.file(rom.path(archive))
    finally:
        rom.f.close()


def _narc_files(path):
    rom = g5rom._Rom(path)
    try:
        code = rom.game_code
        raw = {name: rom.file(rom.path(nitro)) for name, nitro in ARCHIVES.items()}
    finally:
        rom.f.close()
    return code, {name: g5rom.narc(data) for name, data in raw.items()}


def zone_header(headers, zone):
    """Full u16 encountId at +0x14; g5rom.header() masks it for display."""
    raw = headers[zone * ZONE_HEADER_SIZE:(zone + 1) * ZONE_HEADER_SIZE]
    if len(raw) != ZONE_HEADER_SIZE:
        return {"zone": zone, "supported": False, "blocker": "zone outside header table"}
    return {
        "zone": zone,
        "supported": True,
        "blocker": None,
        "map_type": raw[0],
        "npc_cache": raw[1],
        "area": struct.unpack_from("<H", raw, 2)[0],
        "matrix": struct.unpack_from("<H", raw, 4)[0],
        "scripts": struct.unpack_from("<H", raw, 6)[0],
        "init_scripts": struct.unpack_from("<H", raw, 8)[0],
        "text": struct.unpack_from("<H", raw, 10)[0],
        "enc": struct.unpack_from("<H", raw, 0x14)[0],
        "entities": struct.unpack_from("<H", raw, 0x16)[0],
        "parent": struct.unpack_from("<H", raw, 0x18)[0],
        "loc_name": struct.unpack_from("<H", raw, 0x1A)[0] & 0x3FF,
    }


def zone_connects(headers, events, zone):
    try:
        connects = g5graph.zone_connects(headers, events, zone)
    except (ValueError, IndexError) as exc:
        return {"zone": zone, "supported": False, "blocker": str(exc), "connects": []}
    out = []
    for connect in connects:
        area = connect["area"]
        row = {key: connect[key] for key in
               ("index", "zone_id", "exit_id", "exit_dir", "exit_type",
                "pos_type", "class")}
        row.update(area_kind=area["kind"], x=area.get("x"), z=area.get("z"))
        out.append(row)
    return {"zone": zone, "supported": True, "blocker": None, "connects": out}


def encounter_fact(headers, members, zone, season=0):
    result = g5encounters.zone_encounter(headers, members, zone, season)
    fact = {"zone": zone, "encounter_id": result.get("encounter_id"),
            "status": result["status"],
            "supported": result["supported"], "blocker": result["blocker"]}
    value = result.get("value")
    if value is None:
        return fact
    fact.update(member_size=value["member_size"], row_count=value["row_count"],
                season_index=value["season_index"], rates=dict(value["rates"]),
                flags=value["flags"], effect_kind=value["effect_kind"],
                enabled_bit=value["enabled_bit"])
    for method in ("grass", "surf", "fishing"):
        fact[method] = [dict(slot) for slot in value["methods"][method]
                        if slot["species"]][:3]
    return fact


def item_fact(table, item_id):
    row = table.lookup(item_id)
    fact = {"id": item_id, "supported": row["supported"],
            "status": SUPPORTED if row["supported"] else BLOCKED,
            "blocker": row["blocker"]}
    if row["supported"]:
        fact.update(name=row["name"], price=row["price"], pocket=row["pocket"],
                    max_stack=row["max_stack"], item_type=row["item_type"],
                    is_ball=row["is_ball"], is_battle_ball=row["is_battle_ball"],
                    machine=row["machine"])
    else:
        # name/name_blocker stay visible; price/pocket/stack stay withheld.
        fact.update(name=row["name"], name_blocker=row["name_blocker"])
    return fact


def offline_render(zone=6, path=BLACK_ROM):
    """Render tiles from the Black ROM permission grid with an explicit loc."""
    game = g5rom.GameData(path)
    chunk = game.zone_map(zone)["chunk"]
    perms = game.permissions(chunk) if chunk is not None else []
    if not perms:
        return {"zone": zone, "supported": False, "blocker": "no permission grid"}
    permission = perms[0]
    width, height, blocked = permission["w"], permission["h"], permission["blocked"]
    first = next((i for i, value in enumerate(blocked) if not value), None)
    if first is None:
        return {"zone": zone, "supported": False, "blocker": "no walkable tile"}
    fx, fy = first % width, first // width
    ox, oy = game.zone_map(zone)["origin"] or (0, 0)
    tiles = {"zone": zone, "walk": [], "blocked": [], "notes": {}}
    for y in range(max(0, fy - 1), min(height, fy + 2)):
        for x in range(max(0, fx - 4), min(width, fx + 5)):
            tile = [ox + x, oy + y]
            (tiles["blocked"] if blocked[y * width + x] else tiles["walk"]).append(tile)
    rendered = gen5map.render(tiles, radius=5,
                              loc={"zone": zone, "x": ox + fx, "y": oy + fy})
    return {"zone": zone, "supported": True, "blocker": None, "chunk": chunk,
            "origin": [ox, oy], "first_free": [fx, fy],
            "walk_count": len(tiles["walk"]), "blocked_count": len(tiles["blocked"]),
            "render": rendered}


def snapshot(path=BLACK_ROM):
    """All Black facts in one read-only pass; unsupported rows keep blockers."""
    code, narcs = _narc_files(path)
    headers = narcs["headers"][0]
    events = narcs["events"]
    members = narcs["encounters"]
    names = g5items.decode_names(narcs["names"][g5items.NAME_MEMBER])
    table = g5items.ItemTable(narcs["items"], names, narcs["battle"][0])
    zone_count = len(headers) // ZONE_HEADER_SIZE

    status_counts = {}
    for zone in range(zone_count):
        status = g5encounters.zone_encounter(headers, members, zone)["status"]
        status_counts[status] = status_counts.get(status, 0) + 1

    zones = {}
    for zone in KEY_ZONES:
        connect_fact = zone_connects(headers, events, zone)
        zones[zone] = {"header": zone_header(headers, zone),
                       "connects": connect_fact["connects"],
                       "connect_supported": connect_fact["supported"],
                       "connect_blocker": connect_fact["blocker"]}

    return {
        "game_code": code,
        "zone_count": zone_count,
        "event_member_count": len(events),
        "encounter_member_count": len(members),
        "encounter_status_counts": status_counts,
        "zones": zones,
        "encounters": {zone: encounter_fact(headers, members, zone)
                       for zone in KEY_ZONES},
        "items": {
            "count": len(table),
            "supported_count": table.supported_count,
            "unsupported_ids": list(table.unsupported_ids),
            "ball_count": table.ball_count,
            "battle_ball_count": table.battle_ball_count,
            "sample": {str(item): item_fact(table, item) for item in (0, 1, 2, 4, 328)},
        },
        "offline_render": offline_render(path=path),
    }


def black_white_diff(archive="a/0/2/6"):
    """Byte-level difference between the two local dumps, no decoder editing."""
    black = nitro_file(BLACK_ROM, archive)
    white = nitro_file(WHITE_ROM, archive)
    return {"archive": archive, "black_size": len(black), "white_size": len(white),
            "size_difference": len(white) - len(black),
            "black_sha1": hashlib.sha1(black).hexdigest(),
            "white_sha1": hashlib.sha1(white).hexdigest(),
            "byte_differences": sum(a != b for a, b in zip(black, white)),
            "identical": black == white}
