#!/usr/bin/env python3
"""Pure, offline calibration engine for the Pokemon Black (IRBO) reader.

No transport, emulator, controller, live RAM, network, input, save, save state
or file write lives here. Callers inject either typed sample dicts holding
in-memory byte strings, or a read_memory(address, size) -> bytes callable plus
a probe list. calibrate() is disabled until given an explicit authorization
object AND a real Black live-gate ok result; absent or blocked gate means fail
closed. calibrate() returns a proposed document only; the reader file is never
written by this module.
"""
import importlib
from collections.abc import Mapping

GAME_CODE = "IRBO"
ROM_SHA1 = "26ad0b9967aa279c4a266ee69f52b9b2332399a5"
READER_ID = "pokemon-black"
MODE = "DISABLED"

# Labels a caller may attach to a real sample. Unknown labels fail validation.
SCREENS = ("title", "field", "battle", "menu")
STATES = ("new-game", "early-game", "mid-game", "late-game", "post-game")

# Fixed-width types get their size from here; string types need an explicit
# size on the probe when a read_memory callable is used.
TYPE_SIZES = {"u8": 1, "u16": 2, "u32": 4, "ascii": None, "string": None}

_FIELD_TEMPLATE = {
    "name": "", "address": None, "type": "", "mask": None, "shift": None,
    "scale": None, "length": None, "values": {}, "confidence": None,
    "note": "", "guardAddress": None, "guardEquals": None,
}
OBSERVATION_FIELDS = tuple(_FIELD_TEMPLATE)


class CalibrationError(Exception):
    """Base class for fail-closed calibration refusals."""


class CalibrationDisabled(CalibrationError):
    """No explicit authorization object was supplied or it is not enabled."""


class LiveGateUnavailable(CalibrationError):
    """No Black live-gate ok result could be obtained."""


class CalibrationAuthorization:
    """Explicit opt-in. Constructing one does not grant calibration by itself."""

    def __init__(self, enabled=False, reason=""):
        self.enabled = bool(enabled)
        self.reason = str(reason)


def _load_gate():
    try:
        return importlib.import_module("tools.black_live_gate")
    except ImportError:
        return None


def _validate_gate(module, result):
    """Accept only a genuine, fully capped GateResult from the real gate."""
    result_type = getattr(module, "GateResult", None)
    if result_type is None or not isinstance(result, result_type):
        raise LiveGateUnavailable("gate result is not a GateResult")
    if result.ok is not True:
        raise LiveGateUnavailable("gate result is not ok")
    if getattr(result, "blocker", None) is not None:
        raise LiveGateUnavailable("gate result has a blocker")
    caps_func = getattr(result, "caps", None)
    if not callable(caps_func):
        raise LiveGateUnavailable("gate result has no caps()")
    caps = caps_func()
    fields = tuple(field for _key, field in getattr(module, "FIELDS", ()))
    if not fields or not isinstance(caps, Mapping):
        raise LiveGateUnavailable("gate caps are missing or malformed")
    if any(field not in caps or caps[field] is None for field in fields):
        raise LiveGateUnavailable("gate caps are incomplete")
    if caps.get("serialization_ack") != getattr(module, "SERIALIZATION_ACK", None):
        raise LiveGateUnavailable("gate serialization acknowledgment is invalid")
    if caps.get("stop_on_ambiguous") is not True:
        raise LiveGateUnavailable("gate stop_on_ambiguous is not true")
    port = caps.get("port")
    if (not isinstance(port, int) or isinstance(port, bool)
            or not 1 <= port <= 65535
            or port in getattr(module, "RESERVED_PORTS", ())):
        raise LiveGateUnavailable("gate port is invalid")
    for key in ("max_steps", "max_turns", "max_encounters", "max_heals",
                "timeout_seconds"):
        value = caps.get(key)
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            raise LiveGateUnavailable("gate cap %s is invalid" % key)
    return result


def _gate_result(env=None, config=None, loader=None):
    """Ask the real gate; never synthesize authorization here.

    check_live_authorization() only reads the supplied env/config mappings and
    opens nothing. A missing module, missing API, raised error, non-ok or
    malformed result all fail closed. env/config let tests exercise the gate
    with in-memory data; live callers leave them unset so os.environ is used.
    """
    module = _load_gate() if loader is None else loader()
    if module is None:
        raise LiveGateUnavailable("live gate module missing")
    check = getattr(module, "check_live_authorization", None)
    if not callable(check):
        raise LiveGateUnavailable("live gate API missing")
    try:
        result = check(env=env, config=config)
    except Exception as exc:
        raise LiveGateUnavailable("live gate check failed: %s" % exc)
    return _validate_gate(module, result)


def _validate(sample, index):
    if not isinstance(sample, dict):
        raise ValueError("sample %d is not a dict" % index)
    name = sample.get("name")
    screen = sample.get("screen")
    state = sample.get("state")
    address = sample.get("address")
    kind = sample.get("type")
    raw = sample.get("bytes")
    if not isinstance(name, str) or not name:
        raise ValueError("sample %d missing name" % index)
    if screen not in SCREENS or state not in STATES:
        raise ValueError("sample %d needs known screen/state labels" % index)
    if not isinstance(address, int) or isinstance(address, bool) or address < 0:
        raise ValueError("sample %d has invalid address" % index)
    if kind not in TYPE_SIZES:
        raise ValueError("sample %d has unknown type" % index)
    if not isinstance(raw, (bytes, bytearray)):
        raise ValueError("sample %d has no in-memory bytes" % index)
    return {"name": name, "screen": screen, "state": state,
            "address": address, "type": kind, "bytes": bytes(raw)}


def _decode(kind, raw):
    if kind == "u8":
        if len(raw) < 1:
            raise ValueError("u8 sample shorter than 1 byte")
        return str(int.from_bytes(raw[:1], "little"))
    if kind == "u16":
        if len(raw) < 2:
            raise ValueError("u16 sample shorter than 2 bytes")
        return str(int.from_bytes(raw[:2], "little"))
    if kind == "u32":
        if len(raw) < 4:
            raise ValueError("u32 sample shorter than 4 bytes")
        return str(int.from_bytes(raw[:4], "little"))
    return raw.split(b"\x00", 1)[0].decode("ascii", "replace")


def correlate(samples):
    """Group candidate observations across samples.

    A candidate is (name, address, type). Values that disagree inside one
    known (screen, state) are contradictory: the candidate is refuted and all
    its values dropped. A value is accepted only after a revisit, i.e. it is
    seen in at least two samples. Values seen once are dropped as no-revisit.
    """
    if not isinstance(samples, (list, tuple)):
        raise ValueError("samples must be a list or tuple")
    groups = {}
    for index, item in enumerate(samples):
        sample = _validate(item, index)
        key = (sample["name"], sample["address"], sample["type"])
        groups.setdefault(key, []).append(sample)

    accepted, refuted, dropped = [], [], []
    for (name, address, kind), entries in groups.items():
        contexts = {}
        for sample in entries:
            value = _decode(kind, sample["bytes"])
            ctx = (sample["screen"], sample["state"])
            contexts.setdefault(ctx, {}).setdefault(value, []).append(sample)

        conflicts = {ctx: vals for ctx, vals in contexts.items() if len(vals) > 1}
        if conflicts:
            refuted.append({
                "name": name, "address": address, "type": kind,
                "reason": "contradictory-values",
                "conflicts": [
                    {"screen": ctx[0], "state": ctx[1], "values": sorted(vals)}
                    for ctx, vals in sorted(conflicts.items())
                ],
            })
            for sample in entries:
                dropped.append({
                    "name": name, "address": address, "type": kind,
                    "value": _decode(kind, sample["bytes"]),
                    "reason": "contradictory-values",
                    "screen": sample["screen"], "state": sample["state"],
                })
            continue

        by_value = {}
        for vals in contexts.values():
            for value, items in vals.items():
                by_value.setdefault(value, []).extend(items)

        values = {}
        for value in sorted(by_value):
            items = by_value[value]
            if len(items) < 2:
                dropped.append({
                    "name": name, "address": address, "type": kind,
                    "value": value, "reason": "no-revisit",
                    "screen": items[0]["screen"], "state": items[0]["state"],
                })
                continue
            values[value] = {
                "screens": sorted({i["screen"] for i in items}),
                "states": sorted({i["state"] for i in items}),
                "samples": len(items),
            }
        if not values:
            continue

        observation = dict(_FIELD_TEMPLATE)
        revisits = sum(v["samples"] for v in values.values()) - len(values)
        observation.update({
            "name": name, "address": address, "type": kind, "values": values,
            "note": "revisit-confirmed (%d revisits)" % revisits,
        })
        accepted.append(observation)

    return {"accepted": accepted, "refuted": refuted, "dropped": dropped}


def propose_document(correlation):
    """Build a reviewable proposed reader document from a correlation result."""
    if not isinstance(correlation, dict):
        raise ValueError("correlation must be a dict")
    for key in ("accepted", "refuted", "dropped"):
        if key not in correlation or not isinstance(correlation[key], list):
            raise ValueError("correlation missing %s list" % key)
    return {
        "id": READER_ID,
        "provenance": "proposed-calibration",
        "gameCode": GAME_CODE,
        "romSha1": ROM_SHA1,
        "observations": correlation["accepted"],
        "progress": [],
        "observationFields": dict(_FIELD_TEMPLATE),
        "refuted": correlation["refuted"],
        "dropped": correlation["dropped"],
        "readme": ("PROPOSED ONLY - not written to readers/pokemon-black.json. "
                   "Human review and a live gate are required before use."),
        "notes": ("Addresses, types and value maps are revisit-confirmed only "
                  "from the supplied in-memory samples. No input was sent and "
                  "no game process was touched."),
    }


def propose(samples):
    """Pure helper: correlate typed samples and return the proposed document."""
    return propose_document(correlate(samples))


def collect_samples(probes, read_memory):
    """Turn probe dicts into typed samples using an injected byte reader."""
    if not callable(read_memory):
        raise ValueError("read_memory must be callable")
    result = []
    for probe in probes:
        if not isinstance(probe, dict):
            raise ValueError("probe is not a dict")
        address = probe.get("address")
        if not isinstance(address, int) or isinstance(address, bool) or address < 0:
            raise ValueError("probe has invalid address")
        size = probe.get("size", TYPE_SIZES.get(probe.get("type")))
        if not isinstance(size, int) or isinstance(size, bool) or size <= 0:
            raise ValueError("probe needs an explicit positive size for string types")
        raw = read_memory(address, size)
        if not isinstance(raw, (bytes, bytearray)) or len(raw) != size:
            raise ValueError("read_memory must return exactly size bytes")
        sample = dict(probe)
        sample["bytes"] = bytes(raw)
        result.append(sample)
    return result


def calibrate(authorization=None, samples=None, probes=None, read_memory=None,
              gate_env=None, gate_config=None):
    """Authoritative entry point. Fails closed unless fully authorized.

    gate_env/gate_config are passed straight to the real gate; the engine
    never builds an authorization decision itself. Returns a proposed document;
    never writes a reader file, emits input, or starts or modifies the game.
    """
    if not isinstance(authorization, CalibrationAuthorization) or not authorization.enabled:
        raise CalibrationDisabled("calibration disabled: explicit authorization required")
    _gate_result(env=gate_env, config=gate_config)
    if samples is not None:
        if probes is not None or read_memory is not None:
            raise ValueError("supply samples or probes+read_memory, not both")
        collected = samples
    else:
        if probes is None or read_memory is None:
            raise ValueError("supply samples, or probes plus read_memory")
        collected = collect_samples(probes, read_memory)
    return propose_document(correlate(collected))
