#!/usr/bin/env python3
"""Pure offline helpers for calibrating RAM observations from byte diffs.

No transport, emulator, live RAM, ports, network, builds or file writes live
here. Every input is in-memory bytes or a plain dict, and proposals are returned
as data only. Nothing in this module touches rom/ or readers/.
"""
import re

GAME_CODE = "IRBO"
ROM_SHA1 = "26ad0b9967aa279c4a266ee69f52b9b2332399a5"
READER_ID = "pokemon-black"
RAM_MIN = 0x02000000
RAM_MAX = 0x023FFFFF

OBSERVATION_FIELDS = (
    "name", "address", "type", "mask", "shift", "scale", "length",
    "values", "confidence", "note", "guardAddress", "guardEquals",
)
EMPTY_FIELD_PLACEHOLDERS = {
    "name": "", "address": None, "type": "", "mask": None, "shift": None,
    "scale": None, "length": None, "values": {}, "confidence": None,
    "note": "", "guardAddress": None, "guardEquals": None,
}

FORBIDDEN_CLAIM = re.compile(
    r"\b(screen|screens|party|battle|money|badge|badges|inventory|"
    r"eventwork|team|box)\b", re.I)
HEX_ADDRESS = re.compile(r"0x[0-9a-fA-F]{6,8}\b")
SHA1_RE = re.compile(r"[0-9a-f]{40}\Z")


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _byte_string(value, name):
    if not isinstance(value, (bytes, bytearray)):
        raise ValueError("%s must be bytes or bytearray" % name)
    return bytes(value)


def diff_words(before_bytes, after_bytes, base_address, max_value=0x100000):
    """Return changed aligned 32-bit words between two equal-length buffers.

    Little-endian u32 words. ``small`` marks values within ``max_value``, i.e.
    plausible small counters rather than pointer-like addresses.
    """
    before = _byte_string(before_bytes, "before_bytes")
    after = _byte_string(after_bytes, "after_bytes")
    if len(before) != len(after):
        raise ValueError("before_bytes and after_bytes must have equal lengths")
    if len(before) % 4:
        raise ValueError("byte lengths must be 4-byte aligned")
    if not _is_int(base_address) or base_address < 0:
        raise ValueError("base_address must be a non-negative int")
    if base_address % 4:
        raise ValueError("base_address must be 4-byte aligned")
    if not _is_int(max_value) or max_value < 0:
        raise ValueError("max_value must be a non-negative int")

    changed = []
    for offset in range(0, len(before), 4):
        old = int.from_bytes(before[offset:offset + 4], "little")
        new = int.from_bytes(after[offset:offset + 4], "little")
        if old == new:
            continue
        changed.append({
            "address": base_address + offset,
            "old": old,
            "new": new,
            "small": old <= max_value and new <= max_value,
        })
    return changed


def _check_candidates(values, name):
    if not isinstance(values, (list, tuple)):
        raise ValueError("%s must be a list or tuple" % name)
    for index, candidate in enumerate(values):
        if not isinstance(candidate, dict):
            raise ValueError("%s[%d] must be a dict" % (name, index))
        for field in ("address", "old", "new"):
            if not _is_int(candidate.get(field)):
                raise ValueError("%s[%d] needs integer %s" % (name, index, field))
    return values


def _signature(candidate):
    return (candidate["address"], candidate["old"], candidate["new"])


def _entry(candidate):
    entry = {"address": candidate["address"], "old": candidate["old"],
             "new": candidate["new"]}
    if "small" in candidate:
        entry["small"] = candidate["small"]
    return entry


def require_revisit(candidates_a, candidates_b):
    """Keep a candidate only if the same address and old->new change recur.

    Returns ``(kept, refuted)`` lists of dicts. Kept entries carry a LIVE note;
    refuted entries carry the side and a reason and are never proposed.
    """
    first = _check_candidates(candidates_a, "candidates_a")
    second = _check_candidates(candidates_b, "candidates_b")
    first_keys = {_signature(c) for c in first}
    second_keys = {_signature(c) for c in second}

    kept, refuted = [], []
    for candidate in first:
        entry = _entry(candidate)
        if _signature(candidate) in second_keys:
            entry["note"] = (
                "LIVE calibration revisit 0x%08x: 0x%x->0x%x confirmed "
                "across two byte-diff samples" %
                (candidate["address"], candidate["old"], candidate["new"]))
            kept.append(entry)
        else:
            entry.update(reason="no matching revisit", side="a")
            refuted.append(entry)
    for candidate in second:
        if _signature(candidate) not in first_keys:
            entry = _entry(candidate)
            entry.update(reason="no matching revisit", side="b")
            refuted.append(entry)
    return kept, refuted


def _revisit_note(entry, index):
    note = entry.get("note")
    if not isinstance(note, str) or "LIVE" not in note or not HEX_ADDRESS.search(note):
        raise ValueError("revisited[%d] needs a LIVE note with a hex address" % index)
    claim = FORBIDDEN_CLAIM.search(note)
    if claim:
        raise ValueError("forbidden claim in revisit note: %s" % claim.group(0))
    return note


def propose_observations(revisited, label, rom_sha1):
    """Build a reviewable, reader-shaped proposal from revisited candidates."""
    if not isinstance(revisited, (list, tuple)) or not revisited:
        raise ValueError("revisited must contain at least one candidate")
    if not isinstance(label, str) or not label.strip():
        raise ValueError("label must be a non-empty string")
    claim = FORBIDDEN_CLAIM.search(label)
    if claim:
        raise ValueError("forbidden claim in label: %s" % claim.group(0))
    if not isinstance(rom_sha1, str) or not SHA1_RE.fullmatch(rom_sha1):
        raise ValueError("rom_sha1 must be a 40-character lowercase hex digest")

    observations = []
    seen = set()
    for index, entry in enumerate(revisited):
        if not isinstance(entry, dict):
            raise ValueError("revisited[%d] must be a dict" % index)
        address = entry.get("address")
        if not _is_int(address) or not RAM_MIN <= address <= RAM_MAX:
            raise ValueError("revisited[%d] address must be in main RAM" % index)
        if address % 4:
            raise ValueError("revisited[%d] address must be 4-byte aligned" % index)
        if address in seen:
            raise ValueError("revisited[%d] duplicates address %d" % (index, address))
        seen.add(address)
        note = _revisit_note(entry, index)
        observations.append({
            "name": "%s_0x%08x" % (label, address),
            "address": address,
            "type": "u32",
            "mask": None,
            "shift": None,
            "scale": 1,
            "length": 4,
            "values": {},
            "confidence": 0.9,
            "note": note,
            "guardAddress": None,
            "guardEquals": 0,
        })

    return {
        "id": READER_ID,
        "provenance": "partial live calibration of byte diffs; not a complete typed reader",
        "gameCode": GAME_CODE,
        "romSha1": rom_sha1,
        "observations": observations,
        "progress": [],
        "observationFields": dict(EMPTY_FIELD_PLACEHOLDERS),
        "readme": ("PARTIAL LIVE READER for Pokemon Black IRBO. Only byte-diff "
                   "observations are calibrated. Do not treat this as a complete "
                   "typed reader; other domains are uncalibrated and blocked."),
        "notes": ("In-memory byte diffs only. No transport, port, emulator, input "
                  "or live RAM was used. Proposals are reviewable data, not a "
                  "written reader."),
    }


def validate_proposal(doc):
    """Return True for a valid proposal; raise ValueError on any drift."""
    if not isinstance(doc, dict):
        raise ValueError("proposal must be a dict")
    problems = []
    expected_keys = {"id", "provenance", "gameCode", "romSha1", "observations",
                     "progress", "observationFields", "readme", "notes"}
    if set(doc) != expected_keys:
        problems.append("unexpected or missing top-level keys")

    if doc.get("id") != READER_ID:
        problems.append("id must be pokemon-black")
    if doc.get("gameCode") != GAME_CODE:
        problems.append("gameCode must be IRBO")
    if doc.get("romSha1") != ROM_SHA1:
        problems.append("romSha1 must match rom/black.nds")

    provenance = doc.get("provenance")
    if (not isinstance(provenance, str)
            or "partial live calibration" not in provenance.lower()):
        problems.append("provenance must state partial live calibration")
    else:
        claim = FORBIDDEN_CLAIM.search(provenance)
        if claim:
            problems.append("forbidden claim in provenance: %s" % claim.group(0))
    for field in ("readme", "notes"):
        if not isinstance(doc.get(field), str) or not doc[field].strip():
            problems.append("%s must be non-empty text" % field)

    observations = doc.get("observations")
    if not isinstance(observations, list) or not observations:
        problems.append("observations must be a non-empty list")
    else:
        seen = set()
        for index, obs in enumerate(observations):
            label = "observation %d" % index
            if not isinstance(obs, dict):
                problems.append("%s must be a dict" % label)
                continue
            if set(obs) != set(OBSERVATION_FIELDS):
                problems.append("%s has unknown or missing fields" % label)

            name = obs.get("name")
            if not isinstance(name, str) or not name.strip():
                problems.append("%s needs a name" % label)
            else:
                claim = FORBIDDEN_CLAIM.search(name)
                if claim:
                    problems.append("%s claims %s" % (label, claim.group(0).lower()))

            address = obs.get("address")
            if (not _is_int(address) or not RAM_MIN <= address <= RAM_MAX
                    or address % 4):
                problems.append("%s address must be aligned main RAM" % label)
            elif address in seen:
                problems.append("%s duplicates address %d" % (label, address))
            else:
                seen.add(address)

            if obs.get("type") != "u32":
                problems.append("%s type must be u32" % label)
            for field in ("mask", "shift"):
                if obs.get(field) is not None and not _is_int(obs[field]):
                    problems.append("%s %s must be an int or null" % (label, field))
            scale = obs.get("scale")
            if (isinstance(scale, bool) or not isinstance(scale, (int, float))
                    or scale <= 0):
                problems.append("%s scale must be positive" % label)
            if obs.get("length") != 4:
                problems.append("%s length must be 4" % label)
            if not isinstance(obs.get("values"), dict):
                problems.append("%s values must be a dict" % label)
            confidence = obs.get("confidence")
            if (isinstance(confidence, bool)
                    or not isinstance(confidence, (int, float))
                    or not 0 < confidence <= 1):
                problems.append("%s confidence must be positive and <= 1" % label)

            note = obs.get("note")
            if not isinstance(note, str) or "LIVE" not in note or not HEX_ADDRESS.search(note):
                problems.append("%s needs a LIVE note with a hex address" % label)
            else:
                claim = FORBIDDEN_CLAIM.search(note)
                if claim:
                    problems.append("%s claims %s" % (label, claim.group(0).lower()))

            guard = obs.get("guardAddress")
            if guard is not None and (not _is_int(guard)
                                      or not RAM_MIN <= guard <= RAM_MAX):
                problems.append("%s guardAddress must be main RAM or null" % label)
            if not _is_int(obs.get("guardEquals")):
                problems.append("%s guardEquals must be an int" % label)

    if doc.get("progress") != []:
        problems.append("progress must stay empty")
    if doc.get("observationFields") != EMPTY_FIELD_PLACEHOLDERS:
        problems.append("observationFields must be empty placeholders")

    if problems:
        raise ValueError("; ".join(problems))
    return True
