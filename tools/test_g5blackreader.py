"""Offline tests for the calibrated partial readers/pokemon-black.json.

Accepts only a reader whose provenance says partial live calibration, whose
observations carry live evidence notes, and whose gameCode/SHA-1 match Black.
Rejects templates pretending to be complete, invented observations, wrong ROM
identity, unknown fields, and screen/party/battle claims without new evidence.
No transport, emulator, or game process is used.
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
import test_00_offline  # noqa: E402  (offline guard must load first)

import json  # noqa: E402
import re  # noqa: E402
import unittest  # noqa: E402

ROOT = _TOOLS_DIR.parent
READER = ROOT / "readers" / "pokemon-black.json"

EXPECTED_TOP_LEVEL = {
    "id", "provenance", "gameCode", "romSha1", "observations", "progress",
    "observationFields", "readme", "notes",
}
OBSERVATION_KEYS = {
    "name", "address", "type", "mask", "shift", "scale", "length",
    "values", "confidence", "note", "guardAddress", "guardEquals",
}
EMPTY_FIELD_PLACEHOLDERS = {
    "name": "",
    "address": None,
    "type": "",
    "mask": None,
    "shift": None,
    "scale": None,
    "length": None,
    "values": {},
    "confidence": None,
    "note": "",
    "guardAddress": None,
    "guardEquals": None,
}
ALLOWED_TYPES = {
    "u8", "u16", "u32", "s8", "s16", "s32", "bool", "bits", "ascii",
    "u8_array", "u16_array", "pair", "expr", "pointer",
}
FORBIDDEN_CLAIM = re.compile(
    r"\b(screen|party|battle|money|badge|badges|inventory|eventwork|team|box)", re.I)
LIVE_MARKER = re.compile(
    r"live\s*(?:port\s*)?3336|live\s+(?:calibration|ram|probe|read|evidence|sample)", re.I)
RAM_MIN, RAM_MAX = 0x02000000, 0x023FFFFF
EXPECTED_SHA1 = "26ad0b9967aa279c4a266ee69f52b9b2332399a5"
LIVE_ADDRESSES = (35988512, 35988516, 35988520, 35988528)


def load_reader():
    with READER.open(encoding="utf-8") as handle:
        return json.load(handle)


def _in_ram(value):
    return isinstance(value, int) and not isinstance(value, bool) and RAM_MIN <= value <= RAM_MAX


def _validate_observation(index, obs, problems):
    if not isinstance(obs, dict):
        problems.append("observation %d must be an object" % index)
        return
    label = "observation %d" % index

    if set(obs) != OBSERVATION_KEYS:
        problems.append("%s has unknown or missing fields" % label)
    name = obs.get("name")
    if not isinstance(name, str) or not name.strip():
        problems.append("%s needs a name" % label)
    address = obs.get("address")
    if not _in_ram(address):
        problems.append("%s address must be in main RAM" % label)
    if obs.get("type") not in ALLOWED_TYPES:
        problems.append("%s type is unknown" % label)
    if obs.get("mask") is not None and not isinstance(obs["mask"], int):
        problems.append("%s mask must be an integer or null" % label)
    if obs.get("shift") is not None and not isinstance(obs["shift"], int):
        problems.append("%s shift must be an integer or null" % label)
    scale = obs.get("scale")
    if isinstance(scale, bool) or not isinstance(scale, (int, float)) or scale <= 0:
        problems.append("%s scale must be positive" % label)
    length = obs.get("length")
    if not isinstance(length, int) or isinstance(length, bool) or length <= 0:
        problems.append("%s length must be positive" % label)
    if not isinstance(obs.get("values"), dict):
        problems.append("%s values must be an object" % label)
    confidence = obs.get("confidence")
    if (isinstance(confidence, bool) or not isinstance(confidence, (int, float))
            or not 0 < confidence <= 1):
        problems.append("%s confidence must be positive" % label)
    note = obs.get("note")
    if not isinstance(note, str) or not LIVE_MARKER.search(note):
        problems.append("%s needs a live evidence note" % label)
    if not _in_ram(obs.get("guardAddress")) and obs.get("guardAddress") is not None:
        problems.append("%s guardAddress must be in main RAM or null" % label)
    if not isinstance(obs.get("guardEquals"), int) or isinstance(obs.get("guardEquals"), bool):
        problems.append("%s guardEquals must be an integer" % label)

    claim = FORBIDDEN_CLAIM.search(name or "") or FORBIDDEN_CLAIM.search(note or "")
    if claim:
        problems.append("%s claims %s without new evidence" % (label, claim.group(0).lower()))


def validate(data):
    """Validate the partial-live reader schema; raise ValueError on any drift."""
    if not isinstance(data, dict):
        raise ValueError("reader must be a JSON object")
    problems = []

    missing = EXPECTED_TOP_LEVEL - set(data)
    if missing:
        problems.append("missing keys: %s" % ", ".join(sorted(missing)))
    extra = set(data) - EXPECTED_TOP_LEVEL
    if extra:
        problems.append("unexpected keys: %s" % ", ".join(sorted(extra)))

    if data.get("id") != "pokemon-black":
        problems.append("id must be pokemon-black")
    provenance = data.get("provenance")
    if (not isinstance(provenance, str) or "partial" not in provenance.lower()
            or "live" not in provenance.lower() or "uncalibrated" in provenance.lower()):
        problems.append("provenance must explicitly state partial live calibration")
    if data.get("gameCode") != "IRBO":
        problems.append("gameCode must be IRBO")
    sha1 = data.get("romSha1")
    if not isinstance(sha1, str) or not re.fullmatch(r"[0-9a-f]{40}", sha1):
        problems.append("romSha1 must be a 40-character lowercase hex digest")
    elif sha1 != EXPECTED_SHA1:
        problems.append("romSha1 does not match rom/black.nds")

    observations = data.get("observations")
    if not isinstance(observations, list) or not observations:
        problems.append("observations must contain live-calibrated entries")
    else:
        seen = set()
        for index, obs in enumerate(observations):
            _validate_observation(index, obs, problems)
            if isinstance(obs, dict) and _in_ram(obs.get("address")):
                if obs["address"] in seen:
                    problems.append("conflicting observation address %d" % obs["address"])
                seen.add(obs["address"])

    if data.get("progress") != []:
        problems.append("progress must stay empty until new milestone evidence")

    if data.get("observationFields") != EMPTY_FIELD_PLACEHOLDERS:
        problems.append("observationFields must list every field as an empty placeholder")

    documentation = ("%s %s" % (data.get("readme", ""), data.get("notes", ""))).lower()
    for token in ("live", "partial", "uncalibrated", "blocked"):
        if token not in documentation:
            problems.append("readme/notes must explain the partial live status (%s)" % token)
    if not any(text in documentation for text in ("not a complete", "do not treat", "do not trust")):
        problems.append("readme/notes must warn the reader is not complete")

    if problems:
        raise ValueError("; ".join(problems))
    return True


class BlackReaderSchemaTests(unittest.TestCase):
    def test_partial_reader_validates(self):
        self.assertTrue(validate(load_reader()))

    def test_observations_are_live_position_only(self):
        observations = load_reader()["observations"]
        self.assertEqual(len(observations), 4)
        self.assertEqual(tuple(obs["address"] for obs in observations), LIVE_ADDRESSES)
        for obs in observations:
            with self.subTest(name=obs["name"]):
                self.assertEqual(obs["type"], "u32")
                self.assertIn(obs["name"], {
                    "player_x_tile", "player_y_tile", "player_x_fixed", "player_y_fixed"})
                self.assertTrue(0 < obs["confidence"] <= 1)
                self.assertEqual(obs["guardAddress"], 35988492)
                self.assertTrue(obs["note"].startswith("LIVE 3336:"))
        self.assertEqual(load_reader()["progress"], [])

    def test_field_placeholders_have_exact_empty_keys(self):
        fields = load_reader()["observationFields"]
        self.assertEqual(fields, EMPTY_FIELD_PLACEHOLDERS)
        for key in ("address", "mask", "shift", "scale", "length", "confidence",
                    "guardAddress", "guardEquals"):
            self.assertIsNone(fields[key], key)
        self.assertEqual(fields["values"], {})

    def test_rejects_uncalibrated_or_complete_claiming_provenance(self):
        base = load_reader()
        for provenance in ("uncalibrated template", "calibrated", "hand-written",
                           "complete typed reader", "", None):
            with self.subTest(provenance=provenance):
                candidate = dict(base, provenance=provenance)
                if provenance == "uncalibrated template":
                    candidate["readme"] = "a complete typed reader for all screens"
                with self.assertRaisesRegex(ValueError, "provenance must explicitly state partial"):
                    validate(candidate)

    def test_rejects_observations_without_live_evidence(self):
        base = load_reader()
        fake = dict(base["observations"][0])
        for label, note in (("no note", ""), ("hand-written", "hand-written from a disassembly"),
                            ("not a string", None)):
            with self.subTest(label=label):
                fake["note"] = note
                with self.assertRaisesRegex(ValueError, "live evidence note"):
                    validate(dict(base, observations=[fake]))

    def test_rejects_wrong_rom_identity(self):
        base = load_reader()
        cases = (("gameCode", "IRAO", "gameCode must be IRBO"),
                 ("gameCode", "", "gameCode must be IRBO"),
                 ("romSha1", "0" * 40, "romSha1 does not match"),
                 ("romSha1", "26ad0b99", "romSha1 must be a 40-character"))
        for key, value, message in cases:
            with self.subTest(key=key, value=value):
                with self.assertRaisesRegex(ValueError, message):
                    validate(dict(base, **{key: value}))

    def test_rejects_unknown_or_conflicting_fields(self):
        base = load_reader()
        with self.assertRaisesRegex(ValueError, "unexpected keys: stride"):
            validate(dict(base, stride=4))
        without_notes = dict(base)
        del without_notes["notes"]
        with self.assertRaisesRegex(ValueError, "missing keys: notes"):
            validate(without_notes)

        extra_field = dict(base["observations"][0], offset=0)
        with self.assertRaisesRegex(ValueError, "unknown or missing fields"):
            validate(dict(base, observations=[extra_field]))
        missing_guard = dict(base["observations"][0])
        del missing_guard["guardEquals"]
        with self.assertRaisesRegex(ValueError, "unknown or missing fields"):
            validate(dict(base, observations=[missing_guard]))
        duplicate = [base["observations"][0], dict(base["observations"][0], name="twin")]
        with self.assertRaisesRegex(ValueError, "conflicting observation address"):
            validate(dict(base, observations=duplicate))

    def test_rejects_screen_party_and_battle_claims(self):
        base = load_reader()
        for name in ("screen", "battle_state", "party_count", "money", "badges", "eventwork"):
            with self.subTest(name=name):
                fake = dict(base["observations"][0], name=name)
                with self.assertRaisesRegex(ValueError, "without new evidence"):
                    validate(dict(base, observations=[fake]))
        fake = dict(base["observations"][0], note="LIVE 3336: the battle screen id")
        with self.assertRaisesRegex(ValueError, "without new evidence"):
            validate(dict(base, observations=[fake]))

    def test_documentation_explains_partial_live_status(self):
        data = load_reader()
        documentation = (data["readme"] + " " + data["notes"]).lower()
        for token in ("live", "partial", "uncalibrated", "blocked"):
            with self.subTest(token=token):
                self.assertIn(token, documentation)
        self.assertIn("do not treat", documentation)
        self.assertIn("IRBO", data["readme"])


if __name__ == "__main__":
    unittest.main()
