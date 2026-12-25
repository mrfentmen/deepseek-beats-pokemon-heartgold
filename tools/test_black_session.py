"""Offline tests for the single long-lived Black session.

No emulator, controller, live RAM, port, network, build or file write. The
offline bootstrap is imported first. Proofs are in-memory sample dicts; the
injected sink only records emissions in memory.
"""
import ast
from pathlib import Path
import threading
import time
import unittest

import test_00_offline  # noqa: E402,F401  (offline guard before project imports)

import black_live_gate as gate  # noqa: E402
import black_play  # noqa: E402
import black_session  # noqa: E402


GATE_CONFIG = {
    gate.PORT_KEY: "40001",
    gate.SERIALIZATION_KEY: gate.SERIALIZATION_ACK,
    gate.STEPS_KEY: "50",
    gate.TURNS_KEY: "3",
    gate.ENCOUNTERS_KEY: "3",
    gate.HEALS_KEY: "3",
    gate.TIMEOUT_KEY: "120",
    gate.AMBIGUOUS_KEY: "true",
}


def _gate(**overrides):
    config = dict(GATE_CONFIG)
    config.update(overrides)
    result = gate.check_live_authorization(env={}, config=config)
    assert result.ok, result
    return result


def _sample(clock=1000.0, input_seq=0, tweak=None):
    before = {"capture_seq": 7, "frame": 210, "revision": 4,
              "ram_sha256": "a" * 64, "frame_sha256": "b" * 64}
    after = dict(before)
    sample = {"paused": True, "torn": False, "clock": clock,
              "input_seq": input_seq, "before": before, "after": after}
    if tweak is not None:
        tweak(sample)
    return sample


def _sink(emitted):
    def send(action):
        emitted.append(dict(action))
        return True
    return send


def _authorized(emitted=None, **cap_overrides):
    if emitted is None:
        emitted = []
    return black_session.BlackSession(transport=_sink(emitted),
                                      gate=_gate(**cap_overrides)), emitted


class DefaultDenyTests(unittest.TestCase):
    def test_missing_transport_or_gate_blocks_before_any_input(self):
        emitted = []
        cases = (
            ("nothing", black_session.BlackSession()),
            ("gate only", black_session.BlackSession(gate=_gate())),
            ("transport only", black_session.BlackSession(transport=_sink(emitted))),
            ("gate not ok", black_session.BlackSession(
                transport=_sink(emitted),
                gate=gate.check_live_authorization(env={}, config={}))),
        )
        for name, session in cases:
            with self.subTest(name=name):
                result = session.step({"type": "press"}, _sample())
                self.assertFalse(result["ok"])
                self.assertEqual(result["status"], "BLOCKED")
                self.assertEqual(result["counts"],
                                 {"actions": 0, "steps": 0, "turns": 0,
                                  "encounters": 0, "heals": 0})
                self.assertEqual(result["input_log"], [])
                self.assertTrue(session.status()["blocked"])
                self.assertEqual(session.status()["proof_count"], 0)
        self.assertEqual(emitted, [])

    def test_fake_or_malformed_gate_cannot_unlock(self):
        emitted = []
        forged = gate.GateResult(ok=True, blocker=None, reason="forged",
                                 port=40001, serialization_ack=gate.SERIALIZATION_ACK)
        cases = (
            (forged, "BAD_GATE"),
            (GATE_CONFIG, "NO_GATE"),
            (None, "NO_GATE"),
        )
        for supplied, blocker in cases:
            with self.subTest(supplied=type(supplied).__name__):
                session = black_session.BlackSession(transport=_sink(emitted),
                                                     gate=supplied)
                result = session.step({"type": "press"}, _sample())
                self.assertFalse(result["ok"])
                self.assertEqual(result["blocker"], blocker)
                self.assertIsNone(session.status()["caps"])
        self.assertEqual(emitted, [])

    def test_close_stops_future_input(self):
        session, emitted = _authorized()
        self.assertTrue(session.step({"type": "press"}, _sample(clock=1000.0))["ok"])
        session.close()
        blocked = session.step({"type": "press"}, _sample(clock=1001.0, input_seq=1))
        self.assertFalse(blocked["ok"])
        self.assertEqual(blocked["blocker"], "CLOSED")
        self.assertEqual(emitted, [{"type": "press"}])
        self.assertEqual(session.status()["counts"]["steps"], 1)
        self.assertTrue(session.status()["closed"])


class BudgetTests(unittest.TestCase):
    def test_n_steps_then_cap_reached_no_extra_input(self):
        session, emitted = _authorized(**{gate.STEPS_KEY: "3"})
        for index in range(3):
            result = session.step({"type": "press"},
                                  _sample(clock=1000.0 + index, input_seq=index))
            self.assertTrue(result["ok"], result)
        self.assertEqual(len(emitted), 3)
        fourth = session.step({"type": "press"}, _sample(clock=1003.0, input_seq=3))
        self.assertFalse(fourth["ok"])
        self.assertEqual(fourth["blocker"], "CAP_REACHED")
        self.assertEqual(len(emitted), 3)
        self.assertEqual(fourth["counts"]["steps"], 3)
        self.assertEqual(session.status()["proof_count"], 3)
        self.assertEqual(session.status()["remaining"]["steps"], 0)
        self.assertTrue(session.status()["blocked"])
        sticky = session.step({"type": "press"}, _sample(clock=1004.0, input_seq=4))
        self.assertFalse(sticky["ok"])
        self.assertEqual(sticky["blocker"], "CAP_REACHED")
        self.assertEqual(len(emitted), 3)

    def test_turn_encounter_and_heal_caps_share_one_budget(self):
        for cap_key, action_type, counter in (
            (gate.TURNS_KEY, "turn", "turns"),
            (gate.ENCOUNTERS_KEY, "encounter", "encounters"),
            (gate.HEALS_KEY, "heal", "heals"),
        ):
            with self.subTest(cap_key=cap_key):
                session, emitted = _authorized(**{cap_key: "1"})
                first = session.step({"type": action_type},
                                     _sample(clock=1000.0, input_seq=1))
                self.assertTrue(first["ok"], first)
                second = session.step({"type": action_type},
                                      _sample(clock=1001.0, input_seq=2))
                self.assertFalse(second["ok"])
                self.assertEqual(second["blocker"], "CAP_REACHED")
                self.assertEqual(len(emitted), 1)
                self.assertEqual(session.status()["counts"][counter], 1)
                self.assertEqual(session.status()["counts"]["steps"], 1)

    def test_caps_echoed_exactly_from_gate(self):
        config = dict(GATE_CONFIG)
        config.update({gate.STEPS_KEY: "7", gate.TURNS_KEY: "5",
                       gate.ENCOUNTERS_KEY: "2", gate.HEALS_KEY: "4",
                       gate.TIMEOUT_KEY: "60"})
        authorized = gate.check_live_authorization(env={}, config=config)
        session = black_session.BlackSession(transport=_sink([]), gate=authorized)
        self.assertEqual(session.status()["caps"], authorized.caps())
        self.assertEqual(session.status()["remaining"],
                         {"steps": 7, "turns": 5, "encounters": 2, "heals": 4})

    def test_snapshot_and_step_wrapper_uses_same_budget(self):
        session, emitted = _authorized(**{gate.STEPS_KEY: "1"})
        first = session.snapshot_and_step(_sample(clock=1000.0),
                                          {"type": "press"})
        self.assertTrue(first["ok"], first)
        second = session.snapshot_and_step(_sample(clock=1001.0, input_seq=1),
                                           {"type": "press"})
        self.assertFalse(second["ok"])
        self.assertEqual(second["blocker"], "CAP_REACHED")
        self.assertEqual(len(emitted), 1)


class TimeoutTests(unittest.TestCase):
    def test_sample_clock_timeout_stops_before_input(self):
        session, emitted = _authorized(**{gate.TIMEOUT_KEY: "2"})
        first = session.step({"type": "press"}, _sample(clock=1000.0, input_seq=1))
        self.assertTrue(first["ok"], first)
        late = session.step({"type": "press"}, _sample(clock=1003.0, input_seq=2))
        self.assertFalse(late["ok"])
        self.assertEqual(late["blocker"], "TIMEOUT")
        self.assertEqual(len(emitted), 1)
        self.assertEqual(session.status()["proof_count"], 1)
        self.assertTrue(session.status()["blocked"])

    def test_wall_clock_timeout_stops_before_input(self):
        session, emitted = _authorized(**{gate.TIMEOUT_KEY: "2"})
        session._start_clock = time.monotonic() - 9999  # elapsed > cap
        blocked = session.step({"type": "press"}, _sample())
        self.assertFalse(blocked["ok"])
        self.assertEqual(blocked["blocker"], "TIMEOUT")
        self.assertEqual(emitted, [])
        self.assertEqual(session.status()["proof_count"], 0)


class FailureTests(unittest.TestCase):
    def test_failed_action_is_sticky_and_never_retried(self):
        calls = []

        def failing(action):
            calls.append(dict(action))
            return False

        session = black_session.BlackSession(transport=failing, gate=_gate())
        first = session.step({"type": "press"}, _sample(clock=1000.0, input_seq=1))
        second = session.step({"type": "press"}, _sample(clock=1001.0, input_seq=2))
        self.assertFalse(first["ok"])
        self.assertEqual(first["blocker"], "ACTION_FAILED")
        self.assertFalse(second["ok"])
        self.assertEqual(len(calls), 1)
        self.assertEqual(session.status()["counts"]["actions"], 0)
        self.assertEqual(session.status()["proof_count"], 1)

    def test_transport_exception_is_sticky_and_never_retried(self):
        calls = []

        def raising(action):
            calls.append(dict(action))
            raise RuntimeError("sink-down")

        session = black_session.BlackSession(transport=raising, gate=_gate())
        first = session.step({"type": "press"}, _sample())
        second = session.step({"type": "press"}, _sample(clock=1001.0, input_seq=1))
        self.assertFalse(first["ok"])
        self.assertEqual(first["blocker"], "ACTION_FAILED")
        self.assertIn("sink-down", first["reason"])
        self.assertFalse(second["ok"])
        self.assertEqual(len(calls), 1)

    def test_invalid_proof_blocks_zero_input_and_sticks(self):
        session, emitted = _authorized()
        bad_samples = (
            _sample(tweak=lambda s: s.update(torn=True)),
            _sample(tweak=lambda s: s.update(paused=False)),
            _sample(tweak=lambda s: s["after"].update(frame=211)),
            _sample(tweak=lambda s: s.pop("input_seq")),
            _sample(tweak=lambda s: s.update(clock=float("inf"))),
            "not-a-mapping",
            None,
        )
        for index, bad in enumerate(bad_samples):
            with self.subTest(index=index):
                fresh, fresh_emitted = _authorized()
                result = fresh.step({"type": "press"}, bad)
                self.assertFalse(result["ok"])
                self.assertEqual(result["blocker"], "INVALID_PROOF")
                self.assertEqual(fresh_emitted, [])
                self.assertEqual(fresh.status()["proof_count"], 0)

        blocked = session.step({"type": "press"}, bad_samples[0])
        self.assertFalse(blocked["ok"])
        followup = session.step({"type": "press"}, _sample())
        self.assertFalse(followup["ok"])
        self.assertEqual(emitted, [])
        self.assertEqual(session.status()["proof_count"], 0)


class SerializationTests(unittest.TestCase):
    def test_concurrent_attempt_blocks_second_input(self):
        entered = threading.Event()
        release = threading.Event()
        calls = []

        def slow(action):
            calls.append(dict(action))
            entered.set()
            if not release.wait(5):
                raise RuntimeError("release timeout")
            return True

        session = black_session.BlackSession(transport=slow, gate=_gate())
        outcome = {}

        def worker():
            outcome["first"] = session.step(
                {"type": "press"}, _sample(clock=1000.0, input_seq=1))

        thread = threading.Thread(target=worker, daemon=True)
        thread.start()
        try:
            self.assertTrue(entered.wait(5))
            second = session.step({"type": "press"},
                                  _sample(clock=1001.0, input_seq=2))
        finally:
            release.set()
            thread.join(timeout=5)
        self.assertFalse(thread.is_alive())
        self.assertTrue(outcome["first"]["ok"])
        self.assertFalse(second["ok"])
        self.assertEqual(second["blocker"], "CONCURRENT_CALL")
        self.assertEqual(len(calls), 1)
        self.assertTrue(session.status()["blocked"])


class SourceTests(unittest.TestCase):
    def test_only_stdlib_gate_and_play_are_imported(self):
        source = Path(black_session.__file__).read_text(encoding="utf-8")
        imported = set()
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.Import):
                imported.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                imported.add((node.module or "").split(".")[0])
        self.assertLessEqual(imported, {"collections", "threading", "time",
                                         "black_live_gate", "black_play"})
        for token in ("mcp_client", "socket", "urllib", "subprocess", "requests",
                      "http://", "https://", "connect(", "open(",
                      "black_live_enabled", "test_00_offline"):
            self.assertNotIn(token, source)

    def test_single_play_instance_is_reused_across_steps(self):
        session, emitted = _authorized(**{gate.STEPS_KEY: "3"})
        play = session._play
        self.assertIsInstance(play, black_play.BlackPlay)
        for index in range(3):
            result = session.step({"type": "press"},
                                  _sample(clock=1000.0 + index, input_seq=index))
            self.assertTrue(result["ok"], result)
            self.assertIs(session._play, play)
        self.assertEqual(len(emitted), 3)


if __name__ == "__main__":
    unittest.main()
