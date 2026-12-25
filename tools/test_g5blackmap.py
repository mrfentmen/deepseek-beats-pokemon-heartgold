"""Offline tests for the read-only White -> Black address map.

Every assertion is checked against the real /tmp/aletheia records and the
real sibling White decoder sources. No emulator, transport, ROM write, save,
port, mock transport or game process is used.
"""
import sys
from pathlib import Path

_TOOLS_DIR = Path(__file__).resolve().parent
_BOOTSTRAP = _TOOLS_DIR / "test_00_offline.py"
if not _BOOTSTRAP.exists():
    # Sibling harness keeps the shared offline bootstrap; use the real one.
    _BOOTSTRAP = _TOOLS_DIR.parents[1] / "pokemon-white" / "tools" / "test_00_offline.py"
if not _BOOTSTRAP.exists():
    raise RuntimeError("test_00_offline bootstrap not found")
sys.path.insert(0, str(_BOOTSTRAP.parent))
import test_00_offline  # noqa: F401,E402  (offline guard must load first)

import dataclasses  # noqa: E402
import unittest  # noqa: E402
import g5blackmap as m  # noqa: E402

KNOWN_FUNCTIONS = {
    "BTL_SETUP_Create": (0x02013090, 0x02013090),
    "BTL_SETUP_SetupWild": (0x0201347C, 0x0201347C),
    "BTL_MAIN_ProcInit": (0x021B6120, 0x021B6100),
    "BTL_MAIN_JudgeResult": (0x021BA56C, 0x021BA54C),
    "BTL_SERVER_Create": (0x021BA9E8, 0x021BA9C8),
    "BTL_SERVER_StepSelectEnding": (0x021BB2A0, 0x021BB280),
    "BTLV_EFFECT_GetBattleMain": (0x021F8774, 0x021F8754),
    "FIELD_ENCOUNT_SetupWildBattle": (0x021AA4B0, 0x021AA490),
    "FIELD_ENCOUNT_SetupTrainerBattle": (0x021AA5EC, 0x021AA5CC),
    "EVENT_BATTLE_CreateEncounterTask": (0x0216E838, 0x0216E818),
    "FLD_BTL_INST_TOOL_CreateBtlSetup": (0x021681E8, 0x021681C8),
}

KNOWN_ACCESSORS = {
    "GAMESYSTEM_GetGameData": 0x020120F4,
    "GAME_DATA_GetPlayerPosition": 0x02012AA0,
    "GAME_DATA_GetEventWork": 0x0201296C,
    "ZONEDATA_GetEventWorkAddress": 0x020143CC,
    "MISC_GetBadge": 0x0200C234,
    "MYITEM_SAVEDATA_GetPocket": 0x02007D00,
    "MYITEM_SAVEDATA_GetItemQuantity": 0x02007FB8,
}

KNOWN_CONSTANTS = {
    "PM_VERSION_ID": ("21", "20"),
    "MSG_PROFANITY_NOTICE": ("15", "14"),
    "PM_VERSION_BIT": ("2", "1"),
    "PM_VERSION_MASK": ("0x200000", "0x100000"),
    "PM_VERSION_LEGEND_SPECIES": ("0x283", "0x284"),
}


class SchemaTests(unittest.TestCase):
    def test_frozen_rows_and_unique_keys(self):
        self.assertEqual(len(m.MAP.by_key), len(m.ROWS))
        for row in m.ROWS:
            self.assertIsInstance(row, m.MapRow)
            with self.subTest(row=row.key):
                with self.assertRaises(dataclasses.FrozenInstanceError):
                    row.key = "changed"

    def test_status_and_kind_vocabulary(self):
        for row in m.ROWS:
            self.assertIn(row.status, (m.MAPPED, m.UNKNOWN, m.BLOCKED))
            self.assertIn(row.kind, (m.FUNCTION, m.ROOT, m.DATA,
                                     m.CONSTANT, m.FILE_ID))

    def test_validate_row_accepts_every_built_row(self):
        for row in m.ROWS:
            with self.subTest(row=row.key):
                m.validate_row(row)

    def test_validate_row_rejects_bad_rows(self):
        good = m.MAP.get("BTL_MAIN_ProcInit")
        blocked = m.MAP.get("gBtlvEff")
        constant = m.MAP.get("PM_VERSION_ID")
        bad = (
            dataclasses.replace(good, status="MAYBE"),
            dataclasses.replace(good, kind="GUESS"),
            dataclasses.replace(good, black_address=None),
            dataclasses.replace(good, decomp_source=""),
            dataclasses.replace(good, black_address=0x99999999),
            dataclasses.replace(good, status=m.BLOCKED),
            dataclasses.replace(blocked, black_address=0x021B6100),
            dataclasses.replace(constant, black_value=None),
            dataclasses.replace(good, key=""),
            object(),
        )
        for row in bad:
            with self.subTest(row=row):
                with self.assertRaises((TypeError, ValueError)):
                    m.validate_row(row)

    def test_map_is_read_only(self):
        with self.assertRaises(TypeError):
            m.MAP.by_key["BTL_MAIN_ProcInit"] = None
        with self.assertRaises(AttributeError):
            m.MAP.rows = ()


class KnownRowTests(unittest.TestCase):
    def test_known_battle_and_encounter_functions(self):
        for key, (white, black) in KNOWN_FUNCTIONS.items():
            with self.subTest(key=key):
                row = m.MAP.get(key)
                self.assertEqual(row.status, m.MAPPED)
                self.assertEqual(row.kind, m.FUNCTION)
                self.assertEqual(row.white_address, white)
                self.assertEqual(row.black_address, black)
                self.assertEqual(m.black(key), black)
                self.assertEqual(m.MAP.black(key), black)
                self.assertTrue(row.decomp_source.startswith("src/game/"))
                self.assertTrue(row.evidence.startswith(
                    "layout/function_addrs.tsv:%s@" % key))

    def test_known_symbol_level_accessors(self):
        for key, black in KNOWN_ACCESSORS.items():
            with self.subTest(key=key):
                row = m.MAP.get(key)
                self.assertEqual(row.status, m.MAPPED)
                self.assertIsNone(row.white_address)
                self.assertEqual(row.black_address, black)
                self.assertIn("symbol-level", row.note)

    def test_version_constants(self):
        parsed = m.load_version_constants()
        for key, (black, white) in KNOWN_CONSTANTS.items():
            with self.subTest(key=key):
                row = m.MAP.get(key)
                self.assertEqual(row.status, m.MAPPED)
                self.assertEqual(row.kind, m.CONSTANT)
                self.assertEqual((row.black_value, row.white_value), (black, white))
                self.assertEqual(parsed.get(key), (black, white))
                self.assertIsNone(row.black_address)
                with self.assertRaises(m.UnmappedError):
                    m.black(key)

    def test_every_mapped_function_exists_in_function_addrs_tsv(self):
        records = m.load_function_records()
        for row in m.ROWS:
            if row.kind != m.FUNCTION or not row.mapped:
                continue
            with self.subTest(row=row.key):
                found = records.get(row.decomp_name, ())
                self.assertTrue(any(r.address == row.black_address and
                                    r.source == row.decomp_source for r in found))

    def test_matched_records_prove_known_black_addresses(self):
        for key in ("BTL_MAIN_ProcInit", "BTLV_EFFECT_GetBattleMain"):
            with self.subTest(key=key):
                row = m.MAP.get(key)
                proof = m.find_matched_record(row.decomp_name, row.black_address)
                self.assertIsNotNone(proof)
                self.assertTrue(proof[0].startswith("layout/matched/"))


class UnknownBlockedTests(unittest.TestCase):
    def test_battle_root_has_no_black_proof(self):
        row = m.MAP.get("gBtlvEff")
        self.assertEqual(row.kind, m.ROOT)
        self.assertEqual(row.status, m.BLOCKED)
        self.assertEqual(row.white_address, 0x0220AF40)
        self.assertIsNone(row.black_address)
        self.assertEqual(row.decomp_source, "")
        with self.assertRaisesRegex(m.UnmappedError, "gBtlvEff"):
            m.black("gBtlvEff")

    def test_data_globals_and_rom_file_ids_are_blocked(self):
        blocked = [r for r in m.ROWS if r.kind in (m.DATA, m.FILE_ID)]
        self.assertTrue(blocked)
        for row in blocked:
            with self.subTest(row=row.key):
                self.assertEqual(row.status, m.BLOCKED)
                self.assertIsNone(row.black_address)
                self.assertIsNone(row.black_value)
        for key in ("BADGES", "BAG_ITEMS", "ZONE_ID", "MAP_POS",
                    "GAME_SYSTEM_GLOBAL", "SAVE_CONTROL", "FILE_MAPS"):
            self.assertEqual(m.MAP.get(key).status, m.BLOCKED)

    def test_no_unmapped_row_carries_a_black_value(self):
        for row in m.ROWS:
            if not row.mapped:
                with self.subTest(row=row.key):
                    self.assertIsNone(row.black_address)
                    self.assertIsNone(row.black_value)

    def test_require_black_rejects_constants_and_missing_keys(self):
        with self.assertRaises(m.UnmappedError):
            m.require_black(m.MAP.get("PM_VERSION_ID"))
        with self.assertRaises(KeyError):
            m.MAP.black("NO_SUCH_SYMBOL")


class NoWhiteAsBlackTests(unittest.TestCase):
    def test_white_diff_confirms_every_mapped_function(self):
        diff = m.load_white_diff()
        for row in m.ROWS:
            if row.kind != m.FUNCTION or not row.mapped:
                continue
            if row.white_address is None:
                continue
            with self.subTest(row=row.key):
                blacks = diff.get(row.white_address, frozenset())
                self.assertTrue(blacks, "no white_diff row for %s" % row.key)
                self.assertIn(row.black_address, blacks)
                if any(value != row.white_address for value in blacks):
                    self.assertNotEqual(row.black_address, row.white_address,
                                        "%s: White address leaked as Black" % row.key)

    def test_divergent_pairs_use_black_not_white(self):
        # White overlay functions are shifted; the map must not reuse the
        # White literal even though it is the more visible number in decoders.
        for key, (white, black) in KNOWN_FUNCTIONS.items():
            if white == black:
                continue
            with self.subTest(key=key):
                row = m.MAP.get(key)
                self.assertNotEqual(m.black(key), white)
                self.assertEqual(m.black(key), black)
                self.assertEqual(row.white_address, white)

    def test_white_root_is_not_a_black_address(self):
        self.assertIn(0x0220AF40, m.WHITE_ADDRESSES)
        self.assertNotIn(0x0220AF40,
                         [r.black_address for r in m.ROWS if r.mapped])


if __name__ == "__main__":
    unittest.main()
