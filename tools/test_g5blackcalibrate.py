"""Pure-logic tests for the offline Black calibration engine.

Offline bootstrap must be imported first: local test_00_offline if present,
else the sibling White guard (noted inline) for network blocking only. It is
not a calibration dependency. In-memory byte strings below are sample DATA
passed straight to the pure engine - not a mock transport. No network, ports,
emulator, input, game start or live RAM.
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_SIBLING = os.path.join(os.path.dirname(_HERE), "pokemon-white", "tools")
for _path in (_HERE,):
    if _path not in sys.path:
        sys.path.insert(0, _path)

if os.path.isfile(os.path.join(_HERE, "test_00_offline.py")):
    import test_00_offline  # noqa: E402,F401
else:
    # NOTE: local bootstrap missing; sibling White offline guard used instead.
    if _SIBLING not in sys.path:
        sys.path.insert(0, _SIBLING)
    import test_00_offline  # noqa: E402,F401

import socket  # noqa: E402
import unittest  # noqa: E402

import g5blackcalibrate as cal  # noqa: E402
import black_live_gate as gate  # noqa: E402

FIELDS = ("name", "address", "type", "mask", "shift", "scale", "length",
          "values", "confidence", "note", "guardAddress", "guardEquals")
DOC_KEYS = {"id", "provenance", "gameCode", "romSha1", "observations",
            "progress", "observationFields", "refuted", "dropped",
            "readme", "notes"}


def _sample(**overrides):
    sample = {"name": "player-name", "screen": "field", "state": "early-game",
              "address": 0x02000000, "type": "u8", "bytes": bytes([5])}
    sample.update(overrides)
    return sample


def _gate_config(**overrides):
    # In-memory decision data only: the gate opens no socket and starts no game.
    config = {
        gate.PORT_KEY: 40001,
        gate.SERIALIZATION_KEY: gate.SERIALIZATION_ACK,
        gate.STEPS_KEY: 1,
        gate.TURNS_KEY: 1,
        gate.ENCOUNTERS_KEY: 1,
        gate.HEALS_KEY: 1,
        gate.TIMEOUT_KEY: 1,
        gate.AMBIGUOUS_KEY: "true",
    }
    config.update(overrides)
    return config


class OfflineGuardTests(unittest.TestCase):
    def test_network_is_blocked(self):
        self.assertEqual(test_00_offline._mc.URL, "http://offline.invalid/mcp")
        with self.assertRaisesRegex(RuntimeError, "OFFLINE_TEST_BOOTSTRAP"):
            socket.create_connection(("127.0.0.1", 1))


class ProposedDocumentTests(unittest.TestCase):
    def test_schema_and_rom_identity(self):
        doc = cal.propose([_sample(), _sample(state="mid-game")])
        self.assertEqual(set(doc), DOC_KEYS)
        self.assertEqual(doc["id"], "pokemon-black")
        self.assertEqual(doc["provenance"], "proposed-calibration")
        self.assertEqual(doc["gameCode"], "IRBO")
        self.assertEqual(doc["romSha1"],
                         "26ad0b9967aa279c4a266ee69f52b9b2332399a5")
        self.assertEqual(set(doc["observationFields"]), set(FIELDS))
        self.assertEqual(len(doc["observations"]), 1)
        self.assertEqual(set(doc["observations"][0]), set(FIELDS))
        self.assertEqual(doc["observations"][0]["address"], 0x02000000)
        self.assertEqual(doc["observations"][0]["type"], "u8")
        self.assertEqual(doc["progress"], [])
        self.assertEqual(doc["refuted"], [])
        self.assertEqual(doc["dropped"], [])
        self.assertIn("not written", doc["readme"])

    def test_unknown_label_rejected(self):
        with self.assertRaises(ValueError):
            cal.correlate([_sample(screen="not-a-screen")])
        with self.assertRaises(ValueError):
            cal.correlate([_sample(state="not-a-state")])

    def test_probe_callable_uses_in_memory_bytes(self):
        reads = []

        def read_memory(address, size):
            reads.append((address, size))
            return bytes([5])[:size]

        probe = {"name": "player-name", "screen": "field",
                 "state": "early-game", "address": 0x02000000, "type": "u8"}
        samples = cal.collect_samples([probe], read_memory)
        self.assertEqual(reads, [(0x02000000, 1)])
        self.assertEqual(samples[0]["bytes"], b"\x05")


class RevisitTests(unittest.TestCase):
    def test_single_observation_is_dropped(self):
        result = cal.correlate([_sample()])
        self.assertEqual(result["accepted"], [])
        self.assertEqual(len(result["dropped"]), 1)
        self.assertEqual(result["dropped"][0]["reason"], "no-revisit")

    def test_revisit_accepts_observation(self):
        result = cal.correlate([_sample(), _sample(state="mid-game")])
        self.assertEqual(len(result["accepted"]), 1)
        observation = result["accepted"][0]
        self.assertEqual(observation["values"]["5"]["samples"], 2)
        self.assertEqual(observation["values"]["5"]["states"],
                         ["early-game", "mid-game"])
        self.assertIn("revisit", observation["note"])
        self.assertEqual(result["dropped"], [])

    def test_revisit_of_same_state_also_counts(self):
        result = cal.correlate([_sample(), _sample()])
        self.assertEqual(len(result["accepted"]), 1)
        self.assertEqual(result["accepted"][0]["values"]["5"]["samples"], 2)


class ContradictionTests(unittest.TestCase):
    def test_same_context_different_value_is_refuted_and_dropped(self):
        samples = [_sample(bytes=bytes([5])), _sample(bytes=bytes([6]))]
        result = cal.correlate(samples)
        self.assertEqual(result["accepted"], [])
        self.assertEqual(len(result["refuted"]), 1)
        self.assertEqual(result["refuted"][0]["reason"], "contradictory-values")
        self.assertEqual(result["refuted"][0]["conflicts"][0]["values"],
                         ["5", "6"])
        self.assertEqual(len(result["dropped"]), 2)
        self.assertTrue(all(d["reason"] == "contradictory-values"
                            for d in result["dropped"]))

    def test_different_states_keep_separate_values(self):
        samples = [
            _sample(state="early-game", bytes=bytes([5])),
            _sample(state="early-game", bytes=bytes([5])),
            _sample(state="mid-game", bytes=bytes([6])),
            _sample(state="mid-game", bytes=bytes([6])),
        ]
        result = cal.correlate(samples)
        self.assertEqual(result["refuted"], [])
        self.assertEqual(len(result["accepted"]), 1)
        self.assertEqual(set(result["accepted"][0]["values"]), {"5", "6"})
        self.assertEqual(result["dropped"], [])


class AuthorizationTests(unittest.TestCase):
    def test_disabled_by_default(self):
        with self.assertRaises(cal.CalibrationDisabled):
            cal.calibrate(samples=[_sample()])

    def test_authorization_required(self):
        samples = [_sample(), _sample(state="mid-game")]
        with self.assertRaises(cal.CalibrationDisabled):
            cal.calibrate(authorization=None, samples=samples)
        with self.assertRaises(cal.CalibrationDisabled):
            cal.calibrate(authorization=object(), samples=samples)
        with self.assertRaises(cal.CalibrationDisabled):
            cal.calibrate(
                authorization=cal.CalibrationAuthorization(enabled=False),
                samples=samples)

    def test_enabled_authorization_still_fails_without_live_gate(self):
        # Empty gate inputs make the real gate return ok=False, deterministically.
        with self.assertRaises(cal.LiveGateUnavailable):
            cal.calibrate(
                authorization=cal.CalibrationAuthorization(
                    enabled=True, reason="test-only"),
                samples=[_sample(), _sample(state="mid-game")],
                gate_env={}, gate_config={})


class GateIntegrationTests(unittest.TestCase):
    def test_valid_gate_result_reaches_calibration(self):
        config = _gate_config()
        grant = gate.check_live_authorization(env={}, config=config)
        self.assertIsInstance(grant, gate.GateResult)
        self.assertTrue(grant.ok)

        doc = cal.calibrate(
            authorization=cal.CalibrationAuthorization(enabled=True),
            samples=[_sample(), _sample(state="mid-game")],
            gate_env={}, gate_config=config)

        self.assertEqual(doc["gameCode"], "IRBO")
        self.assertEqual(doc["romSha1"],
                         "26ad0b9967aa279c4a266ee69f52b9b2332399a5")
        self.assertEqual(len(doc["observations"]), 1)
        self.assertEqual(doc["observations"][0]["values"]["5"]["samples"], 2)
        self.assertIn("revisit", doc["observations"][0]["note"])
        self.assertEqual(doc["refuted"], [])
        self.assertEqual(doc["dropped"], [])

    def test_ok_false_and_bad_config_fail_closed(self):
        auth = cal.CalibrationAuthorization(enabled=True)
        samples = [_sample(), _sample(state="mid-game")]
        with self.assertRaises(cal.LiveGateUnavailable):
            cal.calibrate(authorization=auth, samples=samples,
                          gate_env={}, gate_config={})
        bad = _gate_config()
        bad.pop(gate.SERIALIZATION_KEY)
        with self.assertRaises(cal.LiveGateUnavailable):
            cal.calibrate(authorization=auth, samples=samples,
                          gate_env={}, gate_config=bad)

    def test_missing_gate_module_fails_closed(self):
        with self.assertRaises(cal.LiveGateUnavailable):
            cal._gate_result(loader=lambda: None)

    def test_gate_error_fails_closed(self):
        class _BrokenGate:
            def check_live_authorization(self, env=None, config=None):
                raise RuntimeError("gate exploded")

        with self.assertRaisesRegex(cal.LiveGateUnavailable, "gate exploded"):
            cal._gate_result(loader=lambda: _BrokenGate())

    def test_malformed_gate_result_fails_closed(self):
        grant = gate.check_live_authorization(env={}, config=_gate_config())
        self.assertTrue(grant.ok)
        caps = grant.caps()

        class _NoCaps(gate.GateResult):
            def caps(self):
                return {}

        bad_results = (
            {"ok": True},
            gate.GateResult(ok=True, blocker=None, reason="x"),
            _NoCaps(ok=True, blocker=None, reason="x", **caps),
            gate.GateResult(ok=True, blocker=None, reason="x",
                            **dict(caps, serialization_ack="wrong")),
            gate.GateResult(ok=True, blocker=None, reason="x",
                            **dict(caps, stop_on_ambiguous=False)),
            gate.GateResult(ok=False, blocker=gate.PORT_KEY, reason="blocked",
                            **caps),
        )
        for bad in bad_results:
            with self.subTest(bad=type(bad).__name__):
                with self.assertRaises(cal.LiveGateUnavailable):
                    cal._validate_gate(gate, bad)


if __name__ == "__main__":
    unittest.main()
