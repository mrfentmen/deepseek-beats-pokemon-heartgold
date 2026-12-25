"""Disabled-by-default Black play path: input only after an atomic snapshot proof.

No transport, emulator, controller, port, network or file write lives here. A
BlackPlay instance refuses every action until it holds BOTH a genuine ok live
gate result and an injected action sink. Each action consumes one fresh proof
token issued from a validated, paused, torn-free, before==after snapshot.
Expected failures return BLOCKED results; nothing is raised to the caller.
"""
import math
import string
import uuid
from collections.abc import Mapping
from dataclasses import dataclass

from black_live_gate import GateResult

BLOCKED = "BLOCKED"
OK = "OK"
SNAPSHOT_FIELDS = ("capture_seq", "frame", "revision", "ram_sha256", "frame_sha256")
ACTION_CAPS = {
    "steps": "max_steps",
    "turns": "max_turns",
    "encounters": "max_encounters",
    "heals": "max_heals",
}
TYPE_COUNTER = {"turn": "turns", "encounter": "encounters", "heal": "heals"}


class BlackPlayBlocked(Exception):
    """Internal fail-closed signal, converted to a BLOCKED result, never raised."""

    def __init__(self, blocker, reason):
        super().__init__(reason)
        self.blocker = blocker
        self.reason = reason


@dataclass(frozen=True)
class ProofToken:
    """Opaque, single-use handle. Identity and owner bind it to one BlackPlay."""

    owner: str
    proof_id: str
    clock: float
    input_seq: int


def _int(value, name):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("%s must be an int" % name)
    return value


def _digest(value, name):
    if (not isinstance(value, str) or len(value) != 64
            or any(ch not in string.hexdigits for ch in value)):
        raise ValueError("%s must be a 64-char hex digest" % name)
    return value


def require_atomic_snapshot(sample):
    """Validate a paused, torn-free sample whose before/after snapshots match."""
    if not isinstance(sample, Mapping):
        raise ValueError("sample must be a mapping")
    if sample.get("paused") is not True:
        raise ValueError("paused must be exactly True")
    if sample.get("torn") is not False:
        raise ValueError("torn must be exactly False")
    before = sample.get("before")
    after = sample.get("after")
    if not isinstance(before, Mapping) or not isinstance(after, Mapping):
        raise ValueError("before and after must be mappings")
    snapshot = {}
    for name in SNAPSHOT_FIELDS:
        if name not in before or name not in after:
            raise ValueError("snapshot missing %s" % name)
        left, right = before[name], after[name]
        if name in ("ram_sha256", "frame_sha256"):
            left, right = _digest(left, name), _digest(right, name)
        else:
            left, right = _int(left, name), _int(right, name)
        if left != right:
            raise ValueError("snapshot %s changed between before and after" % name)
        snapshot[name] = left
    clock = sample.get("clock")
    if isinstance(clock, bool) or not isinstance(clock, (int, float)) or not math.isfinite(clock):
        raise ValueError("clock must be a finite number")
    if "input_seq" not in sample:
        raise ValueError("input_seq is required")
    return {"paused": True, "torn": False, "before": snapshot,
            "after": dict(snapshot), "clock": clock,
            "input_seq": _int(sample["input_seq"], "input_seq"),
            "ambiguous": sample.get("ambiguous") is True}


def _gate_caps(gate):
    """Accept only a genuine, fully capped GateResult from the real gate."""
    if gate is None:
        raise BlackPlayBlocked("NO_GATE", "no live gate result supplied")
    if not isinstance(gate, GateResult) or gate.ok is not True or gate.blocker is not None:
        raise BlackPlayBlocked("GATE_BLOCKED", "live gate result is not an ok GateResult")
    try:
        caps = gate.caps()
    except Exception as exc:
        raise BlackPlayBlocked("BAD_GATE", "gate caps() failed: %s" % exc)
    if not isinstance(caps, Mapping):
        raise BlackPlayBlocked("BAD_GATE", "gate caps are not a mapping")
    for name in ("port", "serialization_ack", "max_steps", "max_turns",
                 "max_encounters", "max_heals", "timeout_seconds", "stop_on_ambiguous"):
        if name not in caps or caps[name] is None:
            raise BlackPlayBlocked("BAD_GATE", "gate cap %s is missing" % name)
    for field_name in list(ACTION_CAPS.values()) + ["timeout_seconds"]:
        value = caps[field_name]
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise BlackPlayBlocked("BAD_GATE", "gate cap %s is invalid" % field_name)
    if caps["stop_on_ambiguous"] is not True:
        raise BlackPlayBlocked("BAD_GATE", "gate stop_on_ambiguous is not true")
    return caps


class BlackPlay:
    """One bounded play path: one proof, one action, no retries, no default I/O."""

    def __init__(self, transport=None, gate=None):
        self._transport = transport if callable(transport) else None
        self._gate = gate
        self._owner = uuid.uuid4().hex
        self._proofs = {}
        self._last_clock = None
        self._started_clock = None
        self._counts = {"actions": 0, "steps": 0, "turns": 0,
                        "encounters": 0, "heals": 0}
        self._input_log = []
        self._blocked = False
        self._failed = False

    def _result(self, ok_value, blocker, reason, proof_id=None):
        return {
            "ok": ok_value,
            "status": OK if ok_value else BLOCKED,
            "blocker": blocker,
            "reason": reason,
            "proof_id": proof_id,
            "counts": dict(self._counts),
            "input_log": [dict(entry) for entry in self._input_log],
        }

    def _block(self, blocker, reason, proof_id=None):
        self._blocked = True
        return self._result(False, blocker, reason, proof_id)

    def _preflight(self):
        if self._blocked:
            raise BlackPlayBlocked(BLOCKED, "play path is blocked; no further input")
        if self._failed:
            raise BlackPlayBlocked("FAILED_ACTION_NO_RETRY", "a prior action failed")
        _gate_caps(self._gate)
        if self._transport is None:
            raise BlackPlayBlocked("NO_TRANSPORT", "no injected action sink")

    def _issue(self, record):
        clock = record["clock"]
        if self._last_clock is not None and clock <= self._last_clock:
            raise BlackPlayBlocked("CLOCK_NOT_MONOTONIC", "proof clock must increase")
        proof_id = uuid.uuid4().hex
        token = ProofToken(owner=self._owner, proof_id=proof_id,
                           clock=clock, input_seq=record["input_seq"])
        self._proofs[proof_id] = record
        self._last_clock = clock
        if self._started_clock is None:
            self._started_clock = clock
        return token

    def prove_snapshot(self, sample):
        """Return a fresh ProofToken, or a BLOCKED result; never emits input."""
        try:
            self._preflight()
            return self._issue(require_atomic_snapshot(sample))
        except BlackPlayBlocked as exc:
            return self._block(exc.blocker, exc.reason)
        except (ValueError, TypeError, KeyError) as exc:
            return self._block("INVALID_PROOF", str(exc))

    def act(self, action, proof=None):
        """Emit exactly one action iff a fresh, matching proof is supplied."""
        proof_id = getattr(proof, "proof_id", None)
        try:
            self._preflight()
            if not isinstance(proof, ProofToken):
                raise BlackPlayBlocked("NO_PROOF", "act requires a proof token")
            if proof.owner != self._owner:
                raise BlackPlayBlocked("FOREIGN_PROOF", "proof belongs to another play path")
            record = self._proofs.get(proof.proof_id)
            if record is None:
                raise BlackPlayBlocked("STALE_PROOF", "proof is missing or already consumed")
            snapshot = require_atomic_snapshot(record)
            if snapshot["clock"] != proof.clock or snapshot["input_seq"] != proof.input_seq:
                raise BlackPlayBlocked("MISMATCHED_PROOF", "proof does not match its snapshot")
            caps = _gate_caps(self._gate)
            if snapshot["ambiguous"] and caps["stop_on_ambiguous"] is True:
                raise BlackPlayBlocked("AMBIGUOUS", "stop_on_ambiguous is set")
            if (self._started_clock is not None
                    and snapshot["clock"] - self._started_clock > caps["timeout_seconds"]):
                raise BlackPlayBlocked("TIMEOUT", "gate timeout exceeded")
            if not isinstance(action, Mapping):
                raise BlackPlayBlocked("BAD_ACTION", "action must be a mapping")
            counter = TYPE_COUNTER.get(action.get("type"))
            increments = {"steps": 1}
            if counter is not None:
                increments[counter] = increments.get(counter, 0) + 1
            for name, amount in increments.items():
                if self._counts[name] + amount > caps[ACTION_CAPS[name]]:
                    raise BlackPlayBlocked("CAP_REACHED", "%s cap reached" % name)
            # Consume before emitting: one action per proof, no blind retry.
            del self._proofs[proof.proof_id]
            outcome = self._transport(dict(action))
            if outcome is False or (isinstance(outcome, Mapping) and outcome.get("ok") is False):
                self._failed = True
                return self._result(False, "ACTION_FAILED", "action sink reported failure", proof_id)
            self._counts["actions"] += 1
            for name, amount in increments.items():
                self._counts[name] += amount
            self._input_log.append({"proof_id": proof_id, "action": dict(action),
                                    "clock": snapshot["clock"]})
            return self._result(True, None, "input emitted after atomic snapshot proof", proof_id)
        except BlackPlayBlocked as exc:
            return self._block(exc.blocker, exc.reason, proof_id)
        except Exception as exc:
            self._failed = True
            return self._result(False, "ACTION_FAILED", "action sink raised: %s" % exc, proof_id)

    def run_once(self, sample=None, action=None):
        """At most one bounded prove+act cycle. No port, loop or retry."""
        try:
            self._preflight()
            token = self._issue(require_atomic_snapshot(sample))
        except BlackPlayBlocked as exc:
            return self._block(exc.blocker, exc.reason)
        except (ValueError, TypeError, KeyError) as exc:
            return self._block("INVALID_PROOF", str(exc))
        return self.act(action, token)
