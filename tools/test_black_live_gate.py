"""Offline tests for the Black live gate. No transport, no port, no game.

The offline bootstrap is imported first. If this repo has no local
test_00_offline.py yet, fall back to sibling White's and record the source in
BOOTSTRAP_SOURCE; that fallback is a guard, not a mock transport.
"""
import ast
import sys
from pathlib import Path

_TOOLS = Path(__file__).resolve().parent
_BOOTSTRAP = _TOOLS / "test_00_offline.py"
BOOTSTRAP_SOURCE = "local tools/test_00_offline.py"
if not _BOOTSTRAP.exists():
    _BOOTSTRAP = _TOOLS.parent.parent / "pokemon-white" / "tools" / "test_00_offline.py"
    BOOTSTRAP_SOURCE = "sibling pokemon-white/tools/test_00_offline.py (fallback)"
if not _BOOTSTRAP.exists():
    raise RuntimeError("test_00_offline bootstrap not found")

sys.path.insert(0, str(_TOOLS))
sys.path.insert(0, str(_BOOTSTRAP.parent))
import test_00_offline  # noqa: E402,F401  (offline guard before project imports)

import unittest  # noqa: E402
import black_live_gate as gate  # noqa: E402


VALID = {
    gate.PORT_KEY: "40001",
    gate.SERIALIZATION_KEY: gate.SERIALIZATION_ACK,
    gate.STEPS_KEY: "50",
    gate.TURNS_KEY: "10",
    gate.ENCOUNTERS_KEY: "1",
    gate.HEALS_KEY: "1",
    gate.TIMEOUT_KEY: "120",
    gate.AMBIGUOUS_KEY: "true",
}


class BootstrapTests(unittest.TestCase):
    def test_bootstrap_source_is_recorded_and_present(self):
        self.assertTrue(_BOOTSTRAP.is_file(), _BOOTSTRAP)
        if BOOTSTRAP_SOURCE.startswith("sibling"):
            self.assertIn("pokemon-white", str(_BOOTSTRAP))
        else:
            self.assertEqual(_BOOTSTRAP.parent, _TOOLS)


class GateTests(unittest.TestCase):
    def test_all_missing_is_blocked(self):
        result = gate.check_live_authorization(env={}, config={})
        self.assertFalse(result.ok)
        self.assertEqual(result.blocker, gate.PORT_KEY)
        self.assertIsNone(result.port)
        self.assertIsNone(result.max_steps)

    def test_each_missing_field_blocks(self):
        for key in gate.REQUIRED_KEYS:
            with self.subTest(key=key):
                config = dict(VALID)
                config.pop(key)
                result = gate.check_live_authorization(env={}, config=config)
                self.assertFalse(result.ok)
                self.assertEqual(result.blocker, key)

    def test_zero_negative_and_non_int_caps_block(self):
        bad_values = ("0", "-1", "1.5", "1e2", "abc", "", "  ", None,
                      True, 0, -3, 2.5, [])
        for key in gate.INT_KEYS:
            for bad in bad_values:
                with self.subTest(key=key, bad=bad):
                    config = dict(VALID)
                    config[key] = bad
                    result = gate.check_live_authorization(env={}, config=config)
                    self.assertFalse(result.ok)
                    self.assertEqual(result.blocker, key)

    def test_port_rejects_reserved_and_invalid_values(self):
        for port in sorted(gate.RESERVED_PORTS) + [0, -1, 65536, 4.5, "40001x", None, True]:
            with self.subTest(port=port):
                config = dict(VALID)
                config[gate.PORT_KEY] = port
                result = gate.check_live_authorization(env={}, config=config)
                self.assertFalse(result.ok)
                self.assertEqual(result.blocker, gate.PORT_KEY)

    def test_serialization_ack_must_be_exact(self):
        for ack in ("", "1", "true", "yes", "ack", None, 1,
                    "never read memory concurrent with act"):
            with self.subTest(ack=ack):
                config = dict(VALID)
                config[gate.SERIALIZATION_KEY] = ack
                result = gate.check_live_authorization(env={}, config=config)
                self.assertFalse(result.ok)
                self.assertEqual(result.blocker, gate.SERIALIZATION_KEY)

    def test_stop_on_ambiguous_must_be_true(self):
        for flag in ("false", "0", "no", "off", "", None, False, 2):
            with self.subTest(flag=flag):
                config = dict(VALID)
                config[gate.AMBIGUOUS_KEY] = flag
                result = gate.check_live_authorization(env={}, config=config)
                self.assertFalse(result.ok)
                self.assertEqual(result.blocker, gate.AMBIGUOUS_KEY)

    def test_valid_config_is_ok_and_echoes_exact_caps(self):
        result = gate.check_live_authorization(env={}, config=dict(VALID))
        self.assertTrue(result.ok)
        self.assertIsNone(result.blocker)
        self.assertEqual(result.caps(), {
            "port": 40001,
            "serialization_ack": gate.SERIALIZATION_ACK,
            "max_steps": 50,
            "max_turns": 10,
            "max_encounters": 1,
            "max_heals": 1,
            "timeout_seconds": 120,
            "stop_on_ambiguous": True,
        })
        for text in ("port=40001", "max_steps=50", "max_turns=10",
                     "max_encounters=1", "max_heals=1", "timeout_seconds=120",
                     "stop_on_ambiguous=True"):
            self.assertIn(text, result.reason)

    def test_valid_environment_is_accepted(self):
        result = gate.check_live_authorization(env=dict(VALID), config={})
        self.assertTrue(result.ok)
        self.assertEqual(result.port, 40001)

    def test_conflicting_config_and_environment_blocks(self):
        env = {gate.PORT_KEY: "40002"}
        result = gate.check_live_authorization(env=env, config=dict(VALID))
        self.assertFalse(result.ok)
        self.assertEqual(result.blocker, gate.PORT_KEY)

    def test_forbidden_override_cannot_unlock(self):
        for name in gate.FORBIDDEN_OVERRIDES:
            with self.subTest(name=name):
                full = gate.check_live_authorization(env={name: "1"}, config=dict(VALID))
                self.assertFalse(full.ok)
                self.assertEqual(full.blocker, name)
                alone = gate.check_live_authorization(env={name: "1"}, config={})
                self.assertFalse(alone.ok)

    def test_no_transport_import_or_network_call(self):
        source = Path(gate.__file__).read_text(encoding="utf-8")
        tree = ast.parse(source)
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                imported.add((node.module or "").split(".")[0])
        self.assertLessEqual(imported, {"dataclasses", "os", "typing"})
        for token in ("socket", "urlopen", "mcp_client", "subprocess",
                      "requests", "connect(", "urllib"):
            self.assertNotIn(token, source)
        # Under the offline guard, a valid decision still touches no endpoint.
        self.assertTrue(gate.check_live_authorization(env=dict(VALID)).ok)


if __name__ == "__main__":
    unittest.main()
