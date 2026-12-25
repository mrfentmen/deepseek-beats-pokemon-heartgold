"""Golden tests for Black-version facts read from rom/black.nds offline.

test_00_offline must be imported before any project module.  No emulator,
controller, live RAM, network, save, save state, mock transport, or game start.
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_HELPERS = os.path.join(os.path.dirname(os.path.dirname(_HERE)), "pokemon-white", "tools")
for _path in (_HERE, _HELPERS):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import test_00_offline  # noqa: E402,F401  (first project import: offline guard)

import socket  # noqa: E402
import unittest  # noqa: E402

import g5blackdata as black  # noqa: E402
import g5encounters  # noqa: E402
import gen5map  # noqa: E402

ZONE_HEADERS = {
    0:   (4, 74, 226, 0xFFFF, 0, 0, 50, 0, 16),
    6:   (0, 6, 0, 0, 6, 6, 6, 12, 1),
    96:  (0, 34, 0, 1, 96, 96, 10, 192, 6),
    113: (0, 42, 0, 2, 113, 113, 12, 226, 8),
    152: (16, 102, 14, 3, 152, 152, 32, 304, 16),
}
CONNECT_COUNTS = {0: 7, 6: 7, 96: 13, 113: 7, 152: 4}
FIRST_CONNECTS = {
    0:   [(379, 1, 4, "front", "grid"), (1, 0, 35, "fallback", "grid"),
          (375, 0, 4, "front", "grid")],
    6:   [(8, 0, 3, "front", "grid"), (9, 0, 3, "front", "grid"),
          (11, 0, 3, "front", "grid")],
    96:  [(253, 0, 4, "front", "grid"), (100, 0, 3, "front", "grid"),
          (101, 0, 3, "front", "grid")],
    113: [(117, 1, 3, "front", "grid"), (115, 1, 3, "front", "grid"),
          (116, 0, 3, "front", "grid")],
    152: [(153, 0, 2, "front", "grid"), (153, 1, 2, "front", "grid"),
          (6, 6, 4, "front", "grid")],
}
WATER_RATES = {"grass": 0, "double_grass": 0, "shaking_grass": 0, "surf": 3,
               "rippling_water": 1, "fishing": 50, "rippling_fishing": 1}
GRASS_RATES = {"grass": 8, "double_grass": 8, "shaking_grass": 1, "surf": 0,
               "rippling_water": 0, "fishing": 0, "rippling_fishing": 0}
ENCOUNTERS = {
    6:   (0, 232, 1, WATER_RATES, 0, (550, 5, 15)),
    96:  (1, 232, 1, WATER_RATES, 0, (592, 10, 25)),
    113: (2, 928, 4, dict(WATER_RATES, grass=8), 0, (536, 30, 30)),
    152: (3, 232, 1, GRASS_RATES, 0, (504, 8, 8)),
}


def _slot(slot):
    return (slot["species"], slot["min_level"], slot["max_level"])


class BlackDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = black.snapshot()
        cls.identity = black.identity()

    def test_offline_bootstrap_is_active(self):
        self.assertEqual(test_00_offline._mc.URL, "http://offline.invalid/mcp")
        with self.assertRaisesRegex(RuntimeError, "OFFLINE_TEST_BOOTSTRAP"):
            socket.create_connection(("127.0.0.1", 1))
        with self.assertRaisesRegex(RuntimeError, "LEGACY_AUTOMATION_DISABLED"):
            gen5map.explore()

    def test_rom_identity_is_black(self):
        self.assertEqual(self.identity["game_code"], "IRBO")
        self.assertEqual(self.identity["size"], 0x10000000)
        self.assertEqual(self.identity["sha1"],
                         "26ad0b9967aa279c4a266ee69f52b9b2332399a5")
        self.assertEqual(self.data["game_code"], "IRBO")

    def test_table_sizes(self):
        self.assertEqual(self.data["zone_count"], 427)
        self.assertEqual(self.data["event_member_count"], 428)
        self.assertEqual(self.data["encounter_member_count"], 112)
        self.assertEqual(self.data["encounter_status_counts"],
                         {"no_table": 315, "supported": 112})

    def test_key_zone_headers(self):
        for zone, expected in ZONE_HEADERS.items():
            header = self.data["zones"][zone]["header"]
            actual = (header["map_type"], header["area"], header["matrix"],
                      header["enc"], header["entities"], header["parent"],
                      header["loc_name"], header["scripts"], header["npc_cache"])
            with self.subTest(zone=zone):
                self.assertTrue(header["supported"], header["blocker"])
                self.assertEqual(actual, expected)

    def test_key_zone_connects(self):
        for zone, count in CONNECT_COUNTS.items():
            connects = self.data["zones"][zone]["connects"]
            actual = [(c["zone_id"], c["exit_id"], c["exit_type"],
                       c["class"], c["area_kind"]) for c in connects[:3]]
            with self.subTest(zone=zone):
                self.assertEqual(len(connects), count)
                self.assertEqual(actual, FIRST_CONNECTS[zone])

    def test_black_encounter_tables(self):
        for zone, (eid, size, rows, rates, effect, slot) in ENCOUNTERS.items():
            fact = self.data["encounters"][zone]
            method = "grass" if rates["grass"] else "surf"
            with self.subTest(zone=zone):
                self.assertEqual(fact["status"], "supported")
                self.assertTrue(fact["supported"])
                self.assertEqual(fact["encounter_id"], eid)
                self.assertEqual(fact["member_size"], size)
                self.assertEqual(fact["row_count"], rows)
                self.assertEqual(fact["rates"], rates)
                self.assertEqual(fact["effect_kind"], effect)
                self.assertEqual(_slot(fact[method][0]), slot)

    def test_no_encounter_zone_stays_blocked(self):
        fact = self.data["encounters"][0]
        self.assertEqual(fact["status"], "no_table")
        self.assertFalse(fact["supported"])
        self.assertEqual(fact["encounter_id"], 0xFFFF)
        self.assertIn("0xFFFF", fact["blocker"])
        self.assertNotIn("rates", fact)

    def test_unknown_member_is_blocked(self):
        result = g5encounters.decode_encounter_member(b"\x00" * 8)
        self.assertFalse(result["supported"])
        self.assertIsNone(result["value"])
        self.assertIn("0x8", result["blocker"])

    def test_black_item_metadata(self):
        items = self.data["items"]
        self.assertEqual(items["count"], 627)
        self.assertEqual(items["supported_count"], 622)
        self.assertEqual(items["unsupported_ids"], [0, 113, 114, 115, 126])
        self.assertEqual(items["ball_count"], 26)
        self.assertEqual(items["battle_ball_count"], 17)
        for item, name, price, pocket, stack in (
                (1, "Master Ball", 0, "items", 999),
                (2, "Ultra Ball", 1200, "items", 999),
                (4, "Poké Ball", 200, "items", 999),
                (328, "TM01", 10000, "tmhm", 1)):
            row = items["sample"][str(item)]
            with self.subTest(item=item):
                self.assertTrue(row["supported"], row["blocker"])
                self.assertEqual(row["name"], name)
                self.assertEqual(row["price"], price)
                self.assertEqual(row["pocket"], pocket)
                self.assertEqual(row["max_stack"], stack)

    def test_unsupported_item_stays_blocked(self):
        row = self.data["items"]["sample"]["0"]
        self.assertEqual(row["status"], black.BLOCKED)
        self.assertFalse(row["supported"])
        self.assertIn("empty 36-byte sentinel", row["blocker"])
        self.assertNotIn("price", row)
        self.assertNotIn("pocket", row)

    def test_black_white_nitrofs_difference(self):
        zone_diff = black.black_white_diff("a/0/2/6")
        self.assertFalse(zone_diff["identical"])
        self.assertEqual((zone_diff["black_size"], zone_diff["white_size"]),
                         (22228, 22528))
        self.assertEqual(zone_diff["size_difference"], 300)
        self.assertEqual(zone_diff["black_sha1"],
                         "7c9bb86d8c84185afaef35238d6977cd308b869b")
        self.assertEqual(zone_diff["white_sha1"],
                         "4eb9a1426b2a1a9789400bf4a9f33b3c25525693")

        enc_diff = black.black_white_diff("a/1/2/6")
        self.assertFalse(enc_diff["identical"])
        self.assertEqual((enc_diff["black_size"], enc_diff["white_size"]),
                         (35284, 35284))
        self.assertEqual(enc_diff["byte_differences"], 382)
        self.assertNotEqual(enc_diff["black_sha1"], enc_diff["white_sha1"])

    def test_offline_rom_render(self):
        rendered = self.data["offline_render"]
        self.assertTrue(rendered["supported"], rendered["blocker"])
        self.assertEqual(rendered["chunk"], 11)
        self.assertEqual(rendered["origin"], [736, 576])
        self.assertEqual(rendered["first_free"], [13, 0])
        self.assertEqual(rendered["walk_count"], 10)
        self.assertEqual(rendered["blocked_count"], 8)
        self.assertEqual(rendered["render"], " 576 ####P....\n 577 ####.....")


if __name__ == "__main__":
    unittest.main()
