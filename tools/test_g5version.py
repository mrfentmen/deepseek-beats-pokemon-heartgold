"""Offline tests for read-only Gen V ROM version detection.

Real local ROMs cover the two known codes; small synthetic headers cover the
failure modes. No emulator, transport, or game process is used.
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

import os  # noqa: E402
import tempfile  # noqa: E402
import unittest  # noqa: E402
import g5version  # noqa: E402

ROOT = _TOOLS_DIR.parent
BLACK_ROM = ROOT / "rom" / "black.nds"
WHITE_ROM = ROOT / "rom" / "white.nds"


def _header(code, title=b"POKEMON B", tail=b""):
    """Build a minimal NDS header with the code at offset 0x0C."""
    return title.ljust(12, b"\x00") + code + b"01" + tail


class RealRomTests(unittest.TestCase):
    def test_black_rom_is_irbo(self):
        self.assertTrue(BLACK_ROM.is_file(), BLACK_ROM)
        self.assertEqual(g5version.detect(str(BLACK_ROM)), g5version.BLACK)

    def test_white_rom_is_irao(self):
        self.assertTrue(WHITE_ROM.is_file(), WHITE_ROM)
        self.assertEqual(g5version.detect(str(WHITE_ROM)), g5version.WHITE)


class SyntheticHeaderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)

    def _write(self, name, data):
        path = self.dir / name
        path.write_bytes(data)
        return str(path)

    def test_synthetic_irbo_and_irao_headers(self):
        black = self._write("irbo.nds", _header(b"IRBO"))
        white = self._write("irao.nds", _header(b"IRAO", b"POKEMON W"))
        self.assertEqual(g5version.detect(black), g5version.BLACK)
        self.assertEqual(g5version.detect(white), g5version.WHITE)

    def test_truncated_headers_fail_closed(self):
        full = _header(b"IRBO")
        for size in (0, 1, 0x0B, 0x0C, 0x0F):
            with self.subTest(size=size):
                path = self._write("trunc_%d.bin" % size, full[:size])
                self.assertEqual(g5version.detect(path), g5version.UNKNOWN)

    def test_unknown_codes_fail_closed(self):
        for code in (b"IPKE", b"irbo", b"\x00\x00\x00\x00", b"    "):
            with self.subTest(code=code):
                path = self._write("code_%s.bin" % code.hex(), _header(code))
                self.assertEqual(g5version.detect(path), g5version.UNKNOWN)

    def test_ambiguous_files_use_header_only(self):
        irbo_with_irao_later = self._write(
            "amb_irbo.bin", _header(b"IRBO", tail=b"IRAO" * 4))
        self.assertEqual(g5version.detect(irbo_with_irao_later), g5version.BLACK)
        unknown_with_both_later = self._write(
            "amb_unknown.bin", _header(b"IPKE", tail=b"IRBO" + b"IRAO"))
        self.assertEqual(g5version.detect(unknown_with_both_later), g5version.UNKNOWN)

    def test_missing_directory_and_bad_path_fail_closed(self):
        cases = (str(self.dir / "missing.nds"), str(self.dir))
        for path in cases:
            with self.subTest(path=path):
                self.assertEqual(g5version.detect(path), g5version.UNKNOWN)
        self.assertEqual(g5version.detect(None), g5version.UNKNOWN)

    def test_unreadable_file_fails_closed(self):
        path = self._write("locked.nds", _header(b"IRBO"))
        os.chmod(path, 0)
        if os.access(path, os.R_OK):
            self.skipTest("process can read mode-000 files")
        self.assertEqual(g5version.detect(path), g5version.UNKNOWN)


if __name__ == "__main__":
    unittest.main()
