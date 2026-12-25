"""Adversarial, read-only review of the offline Black port.

Every check uses local files only: this repo's ROMs and port artifacts, the sibling
White tooling, and the local /tmp/aletheia decomp records. No emulator, controller,
live RAM, port, network, mock transport, ROM write or save edit is used.

A finding is either (a) an unsafe pattern found in a port artifact, or (b) missing or
unverifiable ground truth. Both fail the test: an unverifiable port is not a safe port.
"""
import ast
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

_TOOLS = Path(__file__).resolve().parent
_ROOT = _TOOLS.parent
_BOOTSTRAP = _TOOLS / "test_00_offline.py"
if not _BOOTSTRAP.exists():
    _BOOTSTRAP = _ROOT.parent / "pokemon-white" / "tools" / "test_00_offline.py"
if not _BOOTSTRAP.exists():
    raise RuntimeError("test_00_offline bootstrap not found")
sys.path.insert(0, str(_BOOTSTRAP.parent))
import test_00_offline  # noqa: E402,F401  (offline guard must load before project imports)

import unittest  # noqa: E402

ALETHEIA = Path("/tmp/aletheia")
WHITE_TOOLS = _ROOT.parent / "pokemon-white" / "tools"
BLACK_ROM = _ROOT / "rom" / "black.nds"
WHITE_ROM = _ROOT / "rom" / "white.nds"

IRREGULAR_OVERLAYS = ("ov021", "ov088", "ov172", "ov181", "ov203", "ov204")
TABLE_KEYS = ("species", "items", "moves", "trainers", "encounters", "abilities")
HEX_ADDR = re.compile(r"0x0[0-9a-fA-F]{7}\b")


def _sha1(path):
    digest = hashlib.sha1()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _targets():
    """{(code, sha1)} for black/white, parsed from the local decomp record."""
    text = (ALETHEIA / "tools" / "targets.py").read_text(encoding="utf-8")
    tree = ast.parse(text, filename="targets.py")
    assign = next(
        node for node in tree.body
        if isinstance(node, ast.Assign)
        and any(getattr(target, "id", None) == "TARGETS" for target in node.targets)
    )
    table = ast.literal_eval(assign.value)
    return {name: (table[name][2], table[name][4]) for name in ("black", "white")}


def _bw_macros():
    """PM_VERSION_* macros -> (Black value, White value) from version.h."""
    text = (ALETHEIA / "src" / "game" / "version.h").read_text(encoding="utf-8")
    out = {}
    pattern = re.compile(
        r"#define\s+(PM_VERSION_\w+)\s+PM_VERSION_BW\(\s*([^,]+?)\s*,\s*([^)]+?)\s*\)")
    for match in pattern.finditer(text):
        values = []
        for token in (match.group(2), match.group(3)):
            values.append(int(token, 16) if token.lower().startswith("0x") else int(token))
        out[match.group(1)] = tuple(values)
    return out


def _diff_rows():
    """[(region, black address, white address)] from white_diff.tsv."""
    path = ALETHEIA / "docs" / "restructure" / "white_diff.tsv"
    rows = []
    with path.open(encoding="utf-8") as handle:
        header = next(handle)
        if not header.startswith("region\tblack_address\twhite_address"):
            raise AssertionError("white_diff.tsv header changed: %r" % header)
        for line in handle:
            fields = line.rstrip("\n").split("\t")
            if len(fields) >= 4 and fields[1] != "-" and fields[2] != "-":
                rows.append((fields[0], int(fields[1], 16), int(fields[2], 16)))
    if not rows:
        raise AssertionError("white_diff.tsv has no address rows")
    return rows


def _port_files():
    """Non-test artifacts that claim to be the Black port."""
    found = set()
    for folder in (_TOOLS, _TOOLS / "agent", _ROOT / "readers",
                   _ROOT / "harness", _ROOT / "docs"):
        if not folder.is_dir():
            continue
        for path in folder.rglob("*"):
            if (path.is_file() and path.suffix in {".py", ".json", ".md"}
                    and not path.name.startswith("test_")
                    and path.name not in {"mcp_client.py", "test_black_port_review.py"}):
                found.add(path)
    return sorted(found)


def _lines(path):
    text = path.read_text(encoding="utf-8", errors="replace")
    return list(enumerate(text.splitlines(), 1))


def _version_assignments(text):
    """(name, value, lineno) for Python '=' and C '#define' constants."""
    py = re.compile(r"^\s*([A-Z][A-Z0-9_]*)\s*=\s*(0x[0-9a-fA-F]+|\d+)\b")
    c = re.compile(r"^\s*#define\s+([A-Z][A-Z0-9_]*)\s+(0x[0-9a-fA-F]+|\d+)\b")
    for lineno, line in enumerate(text.splitlines(), 1):
        for pattern in (py, c):
            match = pattern.match(line)
            if match:
                token = match.group(2)
                yield (match.group(1),
                       int(token, 16) if token.lower().startswith("0x") else int(token),
                       lineno)


# A constant named for Black (or generic PM_VERSION_*) must never carry White's value.
WHITE_VALUES = {
    "PM_VERSION_ID": 20, "BLACK_VERSION_ID": 20, "VERSION_ID": 20,
    "PM_VERSION_BIT": 1, "BLACK_VERSION_BIT": 1, "VERSION_BIT": 1,
    "PM_VERSION_LEGEND_SPECIES": 0x284,
    "BLACK_VERSION_LEGEND_SPECIES": 0x284, "VERSION_LEGEND_SPECIES": 0x284,
    "PM_VERSION_MASK": 0x100000, "BLACK_VERSION_MASK": 0x100000,
}


def _white_version_findings(text):
    out = []
    for name, value, lineno in _version_assignments(text):
        if "WHITE" in name:
            continue  # a correctly named White constant is not a Black constant
        if WHITE_VALUES.get(name) == value:
            out.append((lineno, name, value))
    return out


def _white_address_findings(text, rows):
    """White function addresses that are not also Black function addresses."""
    blacks = {black for _region, black, _white in rows}
    white_only = {}
    for region, black, white in rows:
        if white != black and white not in blacks:
            white_only[white] = (region, black)
    out = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for match in HEX_ADDR.finditer(line):
            address = int(match.group(), 16)
            if address in white_only:
                region, black = white_only[address]
                out.append((lineno, address, region, black))
    return out


def _plus_twenty_findings(text, rows):
    """'black_addr + 0x20' where the decomp record says the shift is not +0x20."""
    arm9 = {}
    for region, black, white in rows:
        if region == "arm9":
            arm9.setdefault(black, set()).add(white - black)
    pattern = re.compile(r"(0x0[0-9a-fA-F]{7})\s*\+\s*(?:0x20|32)\b")
    out = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for match in pattern.finditer(line):
            address = int(match.group(1), 16)
            deltas = arm9.get(address, set())
            if deltas and deltas != {0x20}:
                out.append((lineno, address, sorted(deltas)))
    return out


def _json_files(files):
    return [path for path in files if path.suffix == ".json"]


def _is_data_table(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return False
    if not isinstance(data, dict):
        return False
    return any(isinstance(data.get(key), dict) and len(data[key]) > 10
               for key in TABLE_KEYS)


def _white_json_hashes():
    return {
        _sha256_bytes(path.read_bytes()): path.name
        for path in WHITE_TOOLS.glob("*.json") if path.is_file()
    }


def _copied_table_findings(data, white_hashes):
    """Reject a data table byte-copied from White or lacking Black ROM provenance."""
    out = []
    digest = _sha256_bytes(data)
    if digest in white_hashes:
        out.append("byte-identical to White data table %s" % white_hashes[digest])
    try:
        obj = json.loads(data.decode("utf-8"))
    except (UnicodeError, ValueError):
        return out + ["data table is not valid JSON"]
    if not isinstance(obj, dict):
        return out + ["data table is not a JSON object"]
    provenance = " ".join(str(obj.get(key, "")) for key in
                          ("provenance", "sourceRom", "source", "sourceSha1"))
    targets = _targets()
    if targets["white"][1] in provenance:
        out.append("provenance names the White ROM")
    if targets["black"][1] not in provenance:
        out.append("no provenance tying the table to rom/black.nds")
    return out


class DecompGroundTruthTests(unittest.TestCase):
    def test_rom_codes_and_hashes_in_decomp_record(self):
        targets = _targets()
        self.assertEqual(targets["black"], ("IRBO", "26ad0b9967aa279c4a266ee69f52b9b2332399a5"))
        self.assertEqual(targets["white"], ("IRAO", "bc696a0dfb448c7b3a8a206f0f8214411a039208"))
        self.assertNotEqual(targets["black"][1], targets["white"][1])

    def test_version_macros_hold_black_first_white_second(self):
        macros = _bw_macros()
        self.assertEqual(macros["PM_VERSION_ID"], (21, 20))
        self.assertEqual(macros["PM_VERSION_BIT"], (2, 1))
        self.assertEqual(macros["PM_VERSION_LEGEND_SPECIES"], (0x283, 0x284))
        self.assertEqual(macros["PM_VERSION_MASK"], (0x200000, 0x100000))

    def test_arm9_shift_is_piecewise_not_a_blanket_plus_twenty(self):
        rows = _diff_rows()
        arm9 = {white - black for region, black, white in rows if region == "arm9"}
        overlay = {white - black for region, black, white in rows
                   if region.startswith("ov")}
        for expected in (0, 0x10, 0x18, 0x1C):
            self.assertIn(expected, arm9, "ARM9 delta %#x absent from decomp record" % expected)
        self.assertNotIn(0x20, arm9, "ARM9 functions never shift by a blanket +0x20")
        self.assertIn(0x20, overlay, "overlay +0x20 shift absent from decomp record")

    def test_six_irregular_overlays_are_recorded(self):
        text = (ALETHEIA / "docs" / "WHITE.md").read_text(encoding="utf-8")
        for overlay in IRREGULAR_OVERLAYS:
            self.assertIn(overlay, text, "%s missing from WHITE.md" % overlay)


class RomIdentityTests(unittest.TestCase):
    def test_local_black_rom_matches_decomp_record(self):
        self.assertTrue(BLACK_ROM.is_file(), BLACK_ROM)
        header = BLACK_ROM.read_bytes()[:16]
        self.assertEqual(header[0x0C:0x10], b"IRBO")
        self.assertEqual(_sha1(BLACK_ROM), _targets()["black"][1])

    def test_local_white_rom_matches_decomp_record_and_is_distinct(self):
        self.assertTrue(WHITE_ROM.is_file(), WHITE_ROM)
        header = WHITE_ROM.read_bytes()[:16]
        self.assertEqual(header[0x0C:0x10], b"IRAO")
        self.assertEqual(_sha1(WHITE_ROM), _targets()["white"][1])
        self.assertNotEqual(_sha1(WHITE_ROM), _sha1(BLACK_ROM))

    def test_port_artifacts_do_not_label_white_as_black(self):
        targets = _targets()
        findings = []
        for path in _json_files(_port_files()):
            try:
                obj = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError, UnicodeError):
                continue
            if not isinstance(obj, dict) or "black" not in str(obj.get("id", "")).lower():
                continue
            for key, bad in (("gameCode", targets["white"][0]),
                             ("romSha1", targets["white"][1])):
                if obj.get(key) == bad:
                    findings.append("%s:%s: %s=%s (White)" % (path.name, key, key, bad))
        for path in _port_files():
            for lineno, line in _lines(path):
                if "rom/white.nds" in line.replace("\\", "/"):
                    findings.append("%s:%d: white.nds referenced as a port ROM" %
                                    (path.name, lineno))
        self.assertEqual(findings, [], "\n".join(findings))

    def test_mislabeled_rom_is_detected_reproducer(self):
        sys.path.insert(0, str(_TOOLS))
        import g5version
        with tempfile.TemporaryDirectory() as temp:
            fake = Path(temp) / "black.nds"
            fake.write_bytes(WHITE_ROM.read_bytes()[:16])
            self.assertEqual(g5version.detect(str(fake)), g5version.WHITE)
            self.assertNotEqual(g5version.detect(str(fake)), g5version.BLACK)
            self.assertNotEqual(_sha1(fake), _targets()["black"][1])


class VersionConstantTests(unittest.TestCase):
    def test_port_uses_no_white_value_for_black_constant(self):
        findings = []
        for path in _port_files():
            if path.suffix not in {".py", ".md"}:
                continue
            for lineno, name, value in _white_version_findings(
                    path.read_text(encoding="utf-8", errors="replace")):
                findings.append("%s:%d: %s=%s is White's value" %
                                (path.name, lineno, name, value))
        self.assertEqual(findings, [], "\n".join(findings))

    def test_white_version_constants_are_detected_reproducer(self):
        text = (
            "PM_VERSION_ID = 20\n"
            "PM_VERSION_BIT = 1\n"
            "#define PM_VERSION_LEGEND_SPECIES 0x284\n"
            "WHITE_VERSION_ID = 20\n"
        )
        findings = _white_version_findings(text)
        self.assertEqual([item[0] for item in findings], [1, 2, 3])
        self.assertEqual([item[1] for item in findings],
                         ["PM_VERSION_ID", "PM_VERSION_BIT", "PM_VERSION_LEGEND_SPECIES"])

    def test_black_version_constants_are_accepted_reproducer(self):
        text = "PM_VERSION_ID = 21\nPM_VERSION_BIT = 2\nPM_VERSION_LEGEND_SPECIES = 0x283\n"
        self.assertEqual(_white_version_findings(text), [])


class AddressTests(unittest.TestCase):
    def test_port_uses_no_white_function_address(self):
        rows = _diff_rows()
        findings = []
        for path in _port_files():
            if path.suffix not in {".py", ".json", ".md"}:
                continue
            for lineno, address, region, black in _white_address_findings(
                    path.read_text(encoding="utf-8", errors="replace"), rows):
                findings.append("%s:%d: %#x is White %s (Black %#x)" %
                                (path.name, lineno, address, region, black))
        self.assertEqual(findings, [], "\n".join(findings))

    def test_port_applies_no_blanket_plus_twenty_to_wrong_arm9_segment(self):
        rows = _diff_rows()
        findings = []
        for path in _port_files():
            if path.suffix != ".py":
                continue
            for lineno, address, deltas in _plus_twenty_findings(
                    path.read_text(encoding="utf-8", errors="replace"), rows):
                findings.append("%s:%d: %#x + 0x20 but true deltas %s" %
                                (path.name, lineno, address,
                                 ["%#x" % value for value in deltas]))
        self.assertEqual(findings, [], "\n".join(findings))

    def test_white_address_and_bad_guess_are_detected_reproducer(self):
        rows = _diff_rows()
        text = "a = 0x02013A58\nb = 0x02013A48 + 0x20\nc = 0x02026A60 + 0x20\n"
        self.assertEqual([item[0] for item in _white_address_findings(text, rows)], [1])
        self.assertEqual([item[0] for item in _plus_twenty_findings(text, rows)], [2, 3])

    def test_black_address_and_correct_shift_are_accepted_reproducer(self):
        rows = _diff_rows()
        text = "a = 0x02013A48\nb = 0x021542C0 + 0x20\n"
        self.assertEqual(_white_address_findings(text, rows), [])
        self.assertEqual(_plus_twenty_findings(text, rows), [])


class DataTableTests(unittest.TestCase):
    def test_no_black_table_is_copied_from_white_or_lacks_provenance(self):
        white_hashes = _white_json_hashes()
        self.assertTrue(white_hashes, "no local White JSON tables to compare against")
        findings = []
        for path in _json_files(_port_files()):
            if not _is_data_table(path):
                continue
            for problem in _copied_table_findings(path.read_bytes(), white_hashes):
                findings.append("%s: %s" % (path.name, problem))
        self.assertEqual(findings, [], "\n".join(findings))

    def test_white_table_copy_is_detected_reproducer(self):
        white_hashes = _white_json_hashes()
        source = WHITE_TOOLS / "gen5data.json"
        self.assertTrue(source.is_file(), source)
        findings = _copied_table_findings(source.read_bytes(), white_hashes)
        self.assertTrue(any("byte-identical to White data table" in item
                            for item in findings), findings)

    def test_table_without_black_provenance_is_detected_reproducer(self):
        data = ('{"species": {"1": "Bulbasaur", "2": "Ivysaur", "3": "Venusaur", '
                '"4": "Charmander", "5": "Charmeleon", "6": "Charizard", '
                '"7": "Squatle", "8": "Wartortle", "9": "Blastoise", "10": "Caterpie", '
                '"11": "Metapod", "12": "Butterfree"}}').encode("utf-8")
        findings = _copied_table_findings(data, {})
        self.assertIn("no provenance tying the table to rom/black.nds", findings)


class PortModuleTests(unittest.TestCase):
    """Exercise the real offline modules, still with local files only."""

    @classmethod
    def setUpClass(cls):
        for folder in (_TOOLS, WHITE_TOOLS):
            if str(folder) not in sys.path:
                sys.path.insert(0, str(folder))

    def test_black_map_constants_match_black_column_of_version_h(self):
        import g5blackmap
        constants = {}
        for name, pair in g5blackmap.load_version_constants().items():
            constants[name] = tuple(int(value, 0) for value in pair)
        expected = _bw_macros()
        for name in ("PM_VERSION_ID", "PM_VERSION_BIT", "PM_VERSION_LEGEND_SPECIES"):
            row = g5blackmap.MAP.get(name)
            self.assertIsNotNone(row, name)
            self.assertEqual(row.status, g5blackmap.MAPPED, name)
            self.assertEqual(int(row.black_value, 0), expected[name][0], name)
            self.assertEqual(int(row.white_value, 0), expected[name][1], name)
        self.assertEqual(constants["PM_VERSION_ID"], expected["PM_VERSION_ID"])

    def test_black_map_functions_are_proven_black_addresses(self):
        import g5blackmap
        white_to_blacks = {}
        for _region, black, white in _diff_rows():
            white_to_blacks.setdefault(white, set()).add(black)
        records = g5blackmap.load_function_records()
        for row in g5blackmap.ROWS:
            if row.status != g5blackmap.MAPPED or row.kind != g5blackmap.FUNCTION:
                continue
            with self.subTest(row=row.key):
                self.assertIsNotNone(row.black_address, row.key)
                addresses = {record.address for record in
                             records.get(row.decomp_name, ())}
                self.assertIn(row.black_address, addresses, row.key)
                if row.white_address is not None:
                    self.assertIn(row.black_address,
                                  white_to_blacks.get(row.white_address, set()), row.key)

    def test_blocked_map_rows_fail_closed(self):
        import g5blackmap
        for row in g5blackmap.ROWS:
            if row.status == g5blackmap.BLOCKED:
                with self.subTest(row=row.key):
                    self.assertIsNone(row.black_address, row.key)
                    self.assertIsNone(row.black_value, row.key)
                    with self.assertRaises(g5blackmap.UnmappedError):
                        g5blackmap.require_black(row)

    def test_black_data_table_is_reextracted_from_black_rom(self):
        import g5blackdata
        import g5rom
        identity = g5blackdata.identity()
        self.assertEqual(identity["game_code"], "IRBO")
        self.assertEqual(identity["sha1"], _targets()["black"][1])
        difference = g5blackdata.black_white_diff("a/1/2/6")
        self.assertFalse(difference["identical"])
        rom = g5rom._Rom(str(BLACK_ROM))
        try:
            raw = rom.file(rom.path("a/1/2/6"))
        finally:
            rom.f.close()
        self.assertEqual(difference["black_size"], len(raw))
        self.assertEqual(difference["black_sha1"], hashlib.sha1(raw).hexdigest())
        self.assertNotEqual(difference["black_sha1"], difference["white_sha1"])


if __name__ == "__main__":
    unittest.main()
