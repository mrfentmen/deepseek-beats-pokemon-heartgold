"""Offline tests for the disabled-by-default Black play path.

No emulator, controller, live RAM, port, network, build or game start. The
offline bootstrap is imported before any project import. Sample dicts are
in-memory proof data only; the injected action sink just records emissions.
"""
import ast
import math
from pathlib import Path
import unittest

import test_00_offline  # noqa: E402,F401  (offline guard before project imports)

import black_live_gate as gate  # noqa: E402
import black_play  # noqa: E402


GATE_CONFIG = {
    gate.PORT_KEY: "40001",
    gate.SERIALIZATION_KEY: gate.SERIALIZATION_ACK,
    gate.STEPS_KEY: "50",
    gate.TURNS_KEY: "10",
    gate.ENCOUNTERS_KEY: "3",
    gate.HEALS_KEY: "3",
    gate.TIMEOUT_KEY: "120",
    gate.AMBIGUOUS_KEY: "true",
}


def _sample(clock=1000.0, torn=False, paused=True, input_seq=0, tweak=None):
    before = {"capture_seq": 7, "frame": 210, "revision": 4,
              "ram_sha256": "a" * 64, "frame_sha256": "b" * 64}
    after = dict(before)
    sample = {"paused": paused, "torn": torn, "clock": clock,
              "input_seq": input_seq, "before": before, "after": after}
    if tweak is not None:
        tweak(sample)
    return sample


def _gate(**overrides):
    config = dict(GATE_CONFIG)
    config.update(overrides)
    result = gate.check_live_authorization(env={}, config=config)
    assert result.ok, result
    return result


def _sink(emitted, ok=True):
    def send(action):
        emitted.append(dict(action))
        return ok
    return send


def _authorized(emitted=None, **cap_overrides):
    if emitted is None:
        emitted = []
    return black_play.BlackPlay(transport=_sink(emitted), gate=_gate(**cap_overrides)), emitted


class DefaultDenyTests(unittest.TestCase):
    def test_no_transport_or_gate_blocks_before_proof_zero_input(self):
        play = black_play.BlackPlay()
        proof = play.prove_snapshot(_sample())
        blocked = play.act({"type": "press"}, proof)
        for result in (proof, blocked):
            self.assertFalse(result["ok"])
            self.assertEqual(result["status"], "BLOCKED")
            self.assertEqual(result["input_log"], [])
            self.assertEqual(result["counts"]["actions"], 0)

    def test_gate_not_ok_blocks_zero_input(self):
        emitted = []
        play = black_play.BlackPlay(
            transport=_sink(emitted),
            gate=gate.check_live_authorization(env={}, config={}),
        )
        proof = play.prove_snapshot(_sample())
        blocked = play.act({"type": "press"}, None)
        self.assertFalse(proof["ok"])
        self.assertEqual(proof["blocker"], "GATE_BLOCKED")
        self.assertFalse(blocked["ok"])
        self.assertEqual(emitted, [])
        self.assertEqual(blocked["input_log"], [])

    def test_no_transport_alone_blocks(self):
        proof = black_play.BlackPlay(gate=_gate()).prove_snapshot(_sample())
        self.assertFalse(proof["ok"])
        self.assertEqual(proof["blocker"], "NO_TRANSPORT")


class ProofTests(unittest.TestCase):
    def test_act_without_proof_blocks_zero_input(self):
        play, emitted = _authorized()
        blocked = play.act({"type": "press"}, None)
        self.assertFalse(blocked["ok"])
        self.assertEqual(blocked["blocker"], "NO_PROOF")
        self.assertEqual(emitted, [])
        self.assertEqual(blocked["input_log"], [])

    def test_stale_mismatched_and_torn_proofs_block_zero_input(self):
        play, emitted = _authorized()
        token = play.prove_snapshot(_sample())
        self.assertIsInstance(token, black_play.ProofToken)
        self.assertTrue(play.act({"type": "press"}, token)["ok"])
        self.assertEqual(len(emitted), 1)
        replay = play.act({"type": "press"}, token)
        self.assertFalse(replay["ok"])
        self.assertEqual(replay["blocker"], "STALE_PROOF")
        self.assertEqual(len(emitted), 1)

        other, other_emitted = _authorized()
        foreign = other.prove_snapshot(_sample())
        foreign_result = play.act({"type": "press"}, foreign)
        self.assertFalse(foreign_result["ok"])
        self.assertEqual(foreign_result["blocker"], "BLOCKED")
        self.assertEqual(len(emitted), 1)
        self.assertEqual(other_emitted, [])

        for name, tweak in (
            ("torn", lambda s: s.update(torn=True)),
            ("unpaused", lambda s: s.update(paused=False)),
            ("after_changed", lambda s: s["after"].update(frame=211)),
            ("clock_infinite", lambda s: s.update(clock=math.inf)),
            ("no_input_seq", lambda s: s.pop("input_seq")),
        ):
            with self.subTest(case=name):
                fresh, fresh_emitted = _authorized()
                result = fresh.prove_snapshot(_sample(tweak=tweak))
                self.assertFalse(result["ok"])
                self.assertEqual(result["blocker"], "INVALID_PROOF")
                self.assertEqual(fresh_emitted, [])
                acted = fresh.act({"type": "press"}, None)
                self.assertFalse(acted["ok"])
                self.assertEqual(fresh_emitted, [])

    def test_clock_must_be_monotonic_across_proofs(self):
        play, emitted = _authorized()
        self.assertIsInstance(play.prove_snapshot(_sample(clock=100.0)),
                              black_play.ProofToken)
        result = play.prove_snapshot(_sample(clock=99.0))
        self.assertFalse(result["ok"])
        self.assertEqual(result["blocker"], "CLOCK_NOT_MONOTONIC")
        self.assertEqual(emitted, [])

    def test_valid_proof_emits_exactly_one_action_counts_once(self):
        play, emitted = _authorized()
        token = play.prove_snapshot(_sample(input_seq=3))
        result = play.act({"type": "press"}, token)
        self.assertTrue(result["ok"])
        self.assertIsNone(result["blocker"])
        self.assertEqual(result["proof_id"], token.proof_id)
        self.assertEqual(emitted, [{"type": "press"}])
        self.assertEqual(result["counts"], {"actions": 1, "steps": 1, "turns": 0,
                                            "encounters": 0, "heals": 0})
        self.assertEqual(len(result["input_log"]), 1)
        self.assertEqual(result["input_log"][0]["action"], {"type": "press"})

    def test_second_action_requires_a_fresh_proof(self):
        play, emitted = _authorized()
        first = play.prove_snapshot(_sample(clock=100.0, input_seq=1))
        self.assertTrue(play.act({"type": "press"}, first)["ok"])
        replay = play.act({"type": "press"}, first)
        self.assertFalse(replay["ok"])
        self.assertEqual(replay["blocker"], "STALE_PROOF")
        self.assertEqual(len(emitted), 1)

        fresh_play, fresh_emitted = _authorized()
        p1 = fresh_play.prove_snapshot(_sample(clock=100.0, input_seq=1))
        p2 = fresh_play.prove_snapshot(_sample(clock=101.0, input_seq=2))
        self.assertTrue(fresh_play.act({"type": "press"}, p1)["ok"])
        self.assertTrue(fresh_play.act({"type": "press"}, p2)["ok"])
        self.assertEqual(len(fresh_emitted), 2)

    def test_caps_stop_before_extra_input(self):
        play, emitted = _authorized(**{gate.STEPS_KEY: "1"})
        p1 = play.prove_snapshot(_sample(clock=100.0, input_seq=1))
        p2 = play.prove_snapshot(_sample(clock=101.0, input_seq=2))
        self.assertTrue(play.act({"type": "press"}, p1)["ok"])
        stopped = play.act({"type": "press"}, p2)
        self.assertFalse(stopped["ok"])
        self.assertEqual(stopped["blocker"], "CAP_REACHED")
        self.assertEqual(emitted, [{"type": "press"}])
        self.assertEqual(stopped["counts"]["steps"], 1)

    def test_no_retries_after_failed_action(self):
        emitted = []
        calls = []

        def failing(action):
            calls.append(dict(action))
            emitted.append(dict(action))
            return False

        play = black_play.BlackPlay(transport=failing, gate=_gate())
        token = play.prove_snapshot(_sample())
        first = play.act({"type": "press"}, token)
        second = play.act({"type": "press"}, token)
        self.assertFalse(first["ok"])
        self.assertEqual(first["blocker"], "ACTION_FAILED")
        self.assertFalse(second["ok"])
        self.assertEqual(second["blocker"], "FAILED_ACTION_NO_RETRY")
        self.assertEqual(len(calls), 1)
        self.assertEqual(len(emitted), 1)

    def test_run_once_is_bounded_and_default_denies(self):
        play = black_play.BlackPlay()
        result = play.run_once(_sample(), {"type": "press"})
        self.assertFalse(result["ok"])
        self.assertEqual(result["input_log"], [])
        play2, emitted = _authorized()
        ok = play2.run_once(_sample(), {"type": "press"})
        self.assertTrue(ok["ok"])
        self.assertEqual(len(emitted), 1)
        again = play2.run_once(_sample(clock=1001.0), {"type": "press"})
        self.assertTrue(again["ok"])
        self.assertEqual(len(emitted), 2)
        self.assertEqual(play2._counts["actions"], 2)


class SourceTests(unittest.TestCase):
    def test_no_live_driver_or_transport_imports(self):
        source = Path(black_play.__file__).read_text(encoding="utf-8")
        tree = ast.parse(source)
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                imported.add((node.module or "").split(".")[0])
        self.assertLessEqual(imported, {"math", "string", "uuid", "collections",
                                        "dataclasses", "black_live_gate"})
        for token in ("mcp_client", "socket", "urllib", "subprocess", "requests",
                      "http://", "https://", "connect(", "black_live_enabled"):
            self.assertNotIn(token, source)


if __name__ == "__main__":
    unittest.main()
