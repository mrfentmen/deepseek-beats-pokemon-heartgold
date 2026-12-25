"""One long-lived, fail-closed Black live session.

Owns a single BlackPlay, an injected transport callable and a real GateResult
from black_live_gate.check_live_authorization. The grant is counted once for the
whole session, not reset by each live driver. No port, network, default
transport or file write lives here. Any blocker, cap, timeout, failed action or
exception makes the session permanently sticky; nothing is ever retried.
"""
from collections.abc import Mapping
import threading
import time

import black_live_gate
import black_play

_OK = "OK"
_BLOCKED = "BLOCKED"
_COUNTERS = ("actions", "steps", "turns", "encounters", "heals")
_CAP_FIELD = {
    "steps": "max_steps",
    "turns": "max_turns",
    "encounters": "max_encounters",
    "heals": "max_heals",
}


class BlackSession:
    """Serialized, single-instance play path. Every default denies input.

    ``transport`` must be a callable supplied by the caller; None blocks all
    input. ``gate`` must be a genuine ok GateResult from
    check_live_authorization; no override, dict, substitute or re-reading of
    environment/config is accepted.

    ``step(action, proof_sample)`` validates the gate, caps, clock, timeout and
    serialization, issues one fresh proof directly from the owned BlackPlay,
    and emits at most one action. ``status()`` reports caps, remaining budget,
    counts, sticky-block flag and the number of proofs issued. ``close()``
    stops all further input.
    """

    def __init__(self, transport=None, gate=None):
        self._transport = transport if callable(transport) else None
        self._gate = gate if isinstance(gate, black_live_gate.GateResult) else None
        self._caps = None
        self._play = black_play.BlackPlay(transport=self._transport, gate=self._gate)
        self._lock = threading.Lock()
        self._counts = {name: 0 for name in _COUNTERS}
        self._input_log = []
        self._proof_count = 0
        self._last_clock = None
        self._first_clock = None
        self._start_clock = time.monotonic()
        self._blocked = False
        self._closed = False
        self._sticky_blocker = None
        self._sticky_reason = ""
        self._init_error = None
        try:
            # Same validator BlackPlay uses; no local cap override.
            self._caps = black_play._gate_caps(self._gate)
        except black_play.BlackPlayBlocked as exc:
            self._init_error = (exc.blocker, exc.reason)
        except Exception as exc:
            self._init_error = ("BAD_GATE", "gate validation failed: %s" % exc)
        if self._init_error is None and self._transport is None:
            self._init_error = ("NO_TRANSPORT", "no injected action sink")

    def _remaining(self):
        if self._caps is None:
            return {name: None for name in _CAP_FIELD}
        return {name: self._caps[field] - self._counts[name]
                for name, field in _CAP_FIELD.items()}

    def _result(self, ok_value, blocker, reason, proof_id=None):
        return {
            "ok": ok_value,
            "status": _OK if ok_value else _BLOCKED,
            "blocker": blocker,
            "reason": reason,
            "proof_id": proof_id,
            "counts": dict(self._counts),
            "remaining": self._remaining(),
            "input_log": [dict(entry) for entry in self._input_log],
        }

    def _block(self, blocker, reason, proof_id=None):
        self._blocked = True
        self._sticky_blocker = blocker
        self._sticky_reason = reason
        return self._result(False, blocker, reason, proof_id)

    def _sticky_result(self):
        return self._result(False, self._sticky_blocker, self._sticky_reason)

    def step(self, action, proof_sample=None):
        """Emit at most one action after one fresh proof. Never retries."""
        if not self._lock.acquire(blocking=False):
            if self._blocked:
                return self._sticky_result()
            return self._block("CONCURRENT_CALL", "concurrent session call; input stopped")
        try:
            if self._closed:
                return self._block("CLOSED", "session is closed; no further input")
            if self._blocked:
                return self._sticky_result()
            if self._init_error is not None:
                return self._block(*self._init_error)
            if self._transport is None:
                return self._block("NO_TRANSPORT", "no injected action sink")
            if not isinstance(action, Mapping):
                return self._block("BAD_ACTION", "action must be a mapping")
            try:
                record = black_play.require_atomic_snapshot(proof_sample)
            except (ValueError, TypeError, KeyError) as exc:
                return self._block("INVALID_PROOF", str(exc))
            caps = self._caps
            clock = record["clock"]
            if self._last_clock is not None and clock <= self._last_clock:
                return self._block("CLOCK_NOT_MONOTONIC", "proof clock must increase")
            if (time.monotonic() - self._start_clock > caps["timeout_seconds"]
                    or (self._first_clock is not None
                        and clock - self._first_clock > caps["timeout_seconds"])):
                return self._block("TIMEOUT", "gate timeout exceeded")
            increments = {"steps": 1}
            counter = black_play.TYPE_COUNTER.get(action.get("type"))
            if counter is not None:
                increments[counter] = increments.get(counter, 0) + 1
            for name, amount in increments.items():
                if self._counts[name] + amount > caps[_CAP_FIELD[name]]:
                    return self._block("CAP_REACHED", "%s cap reached" % name)
            token = self._play.prove_snapshot(proof_sample)
            if not isinstance(token, black_play.ProofToken):
                return self._block(token.get("blocker", "NO_PROOF"),
                                   token.get("reason", "proof rejected"))
            self._proof_count += 1
            self._last_clock = clock
            if self._first_clock is None:
                self._first_clock = clock
            result = self._play.act(action, token)
            if not result.get("ok"):
                return self._block(result.get("blocker") or "ACTION_FAILED",
                                   result.get("reason") or "action rejected",
                                   token.proof_id)
            for name, amount in increments.items():
                self._counts[name] += amount
            self._input_log.append({"proof_id": token.proof_id,
                                    "action": dict(action), "clock": clock})
            return self._result(True, None, "input emitted after atomic snapshot proof",
                                token.proof_id)
        except Exception as exc:
            return self._block("SESSION_EXCEPTION",
                               "%s: %s" % (type(exc).__name__, exc))
        finally:
            self._lock.release()

    def snapshot_and_step(self, sample, action):
        """Convenience wrapper with sample first; same fail-closed semantics."""
        return self.step(action, sample)

    def status(self):
        return {
            "caps": dict(self._caps) if self._caps is not None else None,
            "remaining": self._remaining(),
            "counts": dict(self._counts),
            "blocked": self._blocked,
            "closed": self._closed,
            "proof_count": self._proof_count,
            "blocker": self._sticky_blocker,
            "reason": self._sticky_reason,
        }

    def close(self):
        """Stop input permanently. No transport call, no reset of counters."""
        self._closed = True
        self._blocked = True
        self._transport = None
        if self._sticky_blocker is None:
            self._sticky_blocker = "CLOSED"
            self._sticky_reason = "session closed; no further input"
