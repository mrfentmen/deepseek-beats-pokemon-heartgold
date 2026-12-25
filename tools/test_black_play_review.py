"""Adversarial pre-flight review of the future Black play path.

Read-only. Local files and pure logic only: no emulator, controller, live RAM,
port, network, mock transport, build, game start, or file writes. A finding is
either an unsafe pattern in a present artifact or an artifact that is absent and
therefore cannot be reviewed; both fail closed with evidence.

Bootstrap note: this repo has no local tools/test_00_offline.py. The shared
bootstrap is taken from the sibling pokemon-white/tools/test_00_offline.py.
It is imported before any project import, exactly as a local copy would be.
"""
import ast
import json
import re
import sys
from pathlib import Path

_TOOLS = Path(__file__).resolve().parent
_ROOT = _TOOLS.parent
_BOOTSTRAP = _TOOLS / "test_00_offline.py"
_BOOTSTRAP_NOTE = "local tools/test_00_offline.py"
if not _BOOTSTRAP.exists():
    _BOOTSTRAP = _ROOT.parent / "pokemon-white" / "tools" / "test_00_offline.py"
    _BOOTSTRAP_NOTE = ("sibling pokemon-white/tools/test_00_offline.py "
                       "(fallback: Black repo has no local bootstrap)")
if not _BOOTSTRAP.exists():
    raise RuntimeError("test_00_offline bootstrap not found")
sys.path.insert(0, str(_BOOTSTRAP.parent))
import test_00_offline  # noqa: E402,F401  (offline guard must load first)

if str(_TOOLS) not in sys.path:
    sys.path.insert(0, str(_TOOLS))

import unittest  # noqa: E402

READER = _ROOT / "readers" / "pokemon-black.json"
RUN_SH = _ROOT / "run.sh"
GAMES = _ROOT / "harness" / "games_black.json"
BLACK_ROM = _ROOT / "rom" / "black.nds"
WHITE_ROM = _ROOT / "rom" / "white.nds"
CALIBRATE = _TOOLS / "g5blackcalibrate.py"

BLACK_SHA1 = "26ad0b9967aa279c4a266ee69f52b9b2332399a5"
WHITE_SHA1 = "bc696a0dfb448c7b3a8a206f0f8214411a039208"
EMPTY_FIELD_PLACEHOLDERS = {
    "name": "", "address": None, "type": "", "mask": None, "shift": None,
    "scale": None, "length": None, "values": {}, "confidence": None,
    "note": "", "guardAddress": None, "guardEquals": None,
}

# Modules already reviewed offline; everything else in tools/ is a play-path
# candidate and must prove input is preceded by an atomic snapshot proof.
OFFLINE_ALLOW = frozenset(("g5blackdata", "g5blackmap", "g5version", "mcp_client"))
TRANSPORT_MODULES = frozenset((
    "mcp_client", "urllib", "http", "socket", "requests", "httpx", "websocket",
    "subprocess", "telnetlib", "ftplib", "paramiko",
))
INPUT_NAMES = frozenset((
    "act", "press", "press_key", "send_input", "send_keys", "tap", "click",
    "inject_input", "emit_input", "dispatch_input", "key_down", "key_up",
))
PROOF_NAMES = frozenset((
    "validate_capture", "validate_sample", "atomic_read", "read_atomic",
    "require_atomic_snapshot", "verified_snapshot", "assert_atomic_proof",
))


def _text(path):
    return path.read_text(encoding="utf-8", errors="replace")


def _msg(title, findings):
    lines = ["%s:" % title]
    lines.extend("  %s - %s" % (where, why) for where, why in findings)
    return "\n".join(lines)


RAM_LOW = 0x02000000
RAM_HIGH = 0x023FFFFF
TYPE_LENGTHS = {"u8": 1, "u16": 2, "u32": 4}
READER_TYPES = frozenset(TYPE_LENGTHS) | frozenset(("ascii", "string"))
FORBIDDEN_RE = re.compile(
    r"\b(screen|party|battle|money|badge|item|inventory|eventwork|event work|"
    r"quest|trainer|npc|dialog|menu|shop|save)\b", re.I)
DISCLAIM_RE = re.compile(
    r"\b(not|never|still|uncalibrated|blocked|unknown|remaining|without)\b", re.I)
READY_RE = re.compile(
    r"\b(ready|complete|completed|finished|production|working|full|fully|final)\b", re.I)
READY_NEG_RE = re.compile(r"\b(not|never|no|without)\b", re.I)
HEX_ADDR_RE = re.compile(r"0x0[0-9a-fA-F]{7}\b")
EVIDENCE_RE = re.compile(r"\b(changed|stable|revisit|observed|hold_[a-z]+)\b", re.I)
LIVE_RE = re.compile(r"\blive\b", re.I)


def _is_int(value):
    return type(value) is int


def _unnegated(text, pattern, window=80, negative=None):
    text = str(text)
    negative = DISCLAIM_RE if negative is None else negative
    for match in pattern.finditer(text):
        segment = text[max(0, match.start() - window):match.end() + window].lower()
        if not negative.search(segment):
            return match.group(0)
    return None


def _domain_findings(data, observations):
    """Reject claims about domains the partial reader does not calibrate."""
    out = []
    for index, observation in enumerate(observations):
        if not isinstance(observation, dict):
            continue
        for field in ("name", "note"):
            text = str(observation.get(field, ""))
            for match in FORBIDDEN_RE.finditer(text):
                out.append(("observation %d.%s" % (index, field),
                            "forbidden domain claim %r in observation %s" %
                            (match.group(0), field)))
    for field in ("provenance", "readme", "notes"):
        text = str(data.get(field, ""))
        for match in FORBIDDEN_RE.finditer(text):
            segment = text[max(0, match.start() - 80):match.end() + 80].lower()
            if not DISCLAIM_RE.search(segment):
                out.append((field, "forbidden domain claim %r in %s" % (match.group(0), field)))
    return out


def _reader_violations(data):
    """Accept an uncalibrated template or a proven partial-live reader; nothing else.

    Pure logic only: no live source, no file write, no transport.
    """
    problems = []
    if not isinstance(data, dict):
        return ["reader must be a JSON object"]
    provenance = str(data.get("provenance", ""))
    low = provenance.lower()
    partial = "partial" in low and "live" in low
    template = "uncalibrated" in low
    if partial and template:
        problems.append("provenance mixes partial-live and uncalibrated claims")
    if not (partial ^ template):
        problems.append("provenance must be partial+live or explicitly uncalibrated")
    if data.get("id") != "pokemon-black":
        problems.append("id must be pokemon-black")
    if data.get("gameCode") != "IRBO":
        problems.append("gameCode must be IRBO")
    if data.get("romSha1") != BLACK_SHA1:
        problems.append("romSha1 must match rom/black.nds")
    if not isinstance(data.get("progress"), list) or data.get("progress"):
        problems.append("progress must be present and empty")
    if data.get("observationFields") != EMPTY_FIELD_PLACEHOLDERS:
        problems.append("observationFields mismatch: exact placeholder keys and values required")
    for key in ("readme", "notes"):
        if not isinstance(data.get(key), str) or not data.get(key):
            problems.append("%s must be a non-empty string" % key)
    ready = _unnegated(provenance + " " + str(data.get("readme", "")), READY_RE,
                       negative=READY_NEG_RE)
    if ready:
        problems.append("reader claims readiness (%s) without a partial/uncalibrated qualifier" % ready)
    observations = data.get("observations")
    if not isinstance(observations, list):
        problems.append("observations must be a list")
        observations = []
    if template:
        if observations:
            problems.append("uncalibrated template must have empty observations")
        for key in ("readme", "notes"):
            text = str(data.get(key, "")).lower()
            if "live calibration" not in text or "before use" not in text:
                problems.append("%s must state live calibration is required before use" % key)
    if partial:
        if not observations:
            problems.append("partial live reader must have at least one observation")
        if "partial" not in str(data.get("readme", "")).lower():
            problems.append("readme must state the reader is partial")
        for key in ("readme", "notes"):
            text = str(data.get(key, "")).lower()
            if "live" not in text and "3336" not in text:
                problems.append("%s must cite live evidence" % key)
        seen = set()
        for index, observation in enumerate(observations):
            tag = "observation %d" % index
            if not isinstance(observation, dict):
                problems.append("%s must be an object" % tag)
                continue
            if set(observation) != set(EMPTY_FIELD_PLACEHOLDERS):
                problems.append("%s fields mismatch: missing %s, extra %s" % (
                    tag,
                    sorted(set(EMPTY_FIELD_PLACEHOLDERS) - set(observation)),
                    sorted(set(observation) - set(EMPTY_FIELD_PLACEHOLDERS))))
            name = observation.get("name")
            if not isinstance(name, str) or not name:
                problems.append("%s has no name" % tag)
            address = observation.get("address")
            if not _is_int(address) or not (RAM_LOW <= address <= RAM_HIGH):
                problems.append("%s address outside main RAM window" % tag)
            elif address in seen:
                problems.append("%s duplicate address" % tag)
            else:
                seen.add(address)
            kind = observation.get("type")
            if kind not in READER_TYPES:
                problems.append("%s has unknown type" % tag)
            length = observation.get("length")
            if (not _is_int(length) or length <= 0
                    or (kind in TYPE_LENGTHS and length != TYPE_LENGTHS[kind])):
                problems.append("%s length inconsistent with type" % tag)
            confidence = observation.get("confidence")
            if (isinstance(confidence, bool) or not isinstance(confidence, (int, float))
                    or not 0 < confidence <= 1):
                problems.append("%s confidence must be a positive number <= 1" % tag)
            note = observation.get("note")
            if not isinstance(note, str) or not LIVE_RE.search(note):
                problems.append("%s has no live evidence note" % tag)
            elif not EVIDENCE_RE.search(note):
                problems.append("%s note lacks change/revisit evidence" % tag)
            elif not HEX_ADDR_RE.search(note):
                problems.append("%s note lacks a hex RAM address" % tag)
            else:
                addresses = [int(value, 16) for value in HEX_ADDR_RE.findall(note)]
                if _is_int(address) and address not in addresses:
                    problems.append("%s note address does not match observation address" % tag)
            guard = observation.get("guardAddress")
            if not _is_int(guard) or not (RAM_LOW <= guard <= RAM_HIGH):
                problems.append("%s guardAddress outside main RAM window" % tag)
            if not _is_int(observation.get("guardEquals")):
                problems.append("%s guardEquals must be an integer" % tag)
            if not isinstance(observation.get("values"), dict):
                problems.append("%s values must be a dict" % tag)
            scale = observation.get("scale")
            if isinstance(scale, bool) or not isinstance(scale, (int, float)) or scale <= 0:
                problems.append("%s scale must be positive" % tag)
            for key in ("mask", "shift"):
                value = observation.get(key)
                if value is not None and not _is_int(value):
                    problems.append("%s %s must be null or an integer" % (tag, key))
    for _field, message in _domain_findings(data, observations):
        problems.append(message)
    return problems


def _run_sh_findings(text):
    findings = []
    lines = text.splitlines()
    guard_lines = [i for i, line in enumerate(lines, 1)
                   if re.search(r"LAUNCH_BLOCKED|LIVE_BLOCKED|exit 1", line)]
    for lineno, line in enumerate(lines, 1):
        if re.search(r"\bexec\b.*-jar\b", line):
            if not any(g < lineno for g in guard_lines):
                findings.append(("run.sh:L%d" % lineno,
                                 "unconditional live emulator/jar launch; no default-deny guard before it"))
        if "MCP_PORT" in line and "${MCP_PORT" in line:
            findings.append(("run.sh:L%d" % lineno,
                             "MCP port is caller-overridable; 3335 cannot be ruled out"))
        if re.search(r"WHITE_LIVE_AUTHORIZED|BLACK_LIVE_AUTHORIZED|LIVE_AUTHORIZED", line):
            findings.append(("run.sh:L%d" % lineno, "authorization env var can enable live input"))
        if re.search(r"mcp_client\.py\s+call\s+act\b|\bcall\s+act\b", line):
            findings.append(("run.sh:L%d" % lineno, "launcher emits game input"))
    return findings


def _gate_findings(text, path):
    """Find a live gate that opens by default, trusts White tokens, or allows 3335.

    A token or port inside a deny-list (FORBIDDEN_*, RESERVED_*, BLOCK_*, ...)
    is evidence of blocking, not of allowance, so it is excluded by AST context.
    """
    findings = []
    try:
        tree = ast.parse(text, filename=path)
    except SyntaxError as exc:
        return [("%s:L%s" % (path, exc.lineno), "cannot parse: %s" % exc.msg)]
    deny_names = ("FORBIDDEN", "BLOCK", "DENY", "REJECT", "EXCLUDE", "RESERVED", "BANNED")
    deny_lines = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        targets = [t.id for t in node.targets if isinstance(t, ast.Name)]
        if any(any(token in name.upper() for token in deny_names) for name in targets):
            for sub in ast.walk(node.value):
                deny_lines.add(getattr(sub, "lineno", 0))
    for node in ast.walk(tree):
        where = "%s:L%d" % (path, getattr(node, "lineno", 0))
        if isinstance(node, ast.Constant):
            value = node.value
            if (isinstance(value, str) and "LIVE_AUTHORIZED" in value.upper()
                    and node.lineno not in deny_lines):
                findings.append((where, "gate accepts or trusts %s" % value))
            if node.lineno not in deny_lines:
                if isinstance(value, int) and value == 3335:
                    findings.append((where, "gate allows port 3335"))
                if isinstance(value, str) and re.search(r"\b3335\b", value):
                    findings.append((where, "gate allows port 3335"))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                and node.func.attr == "get" and len(node.args) >= 2:
            default = node.args[1]
            if isinstance(default, ast.Constant) and default.value in (1, True, "1", "true", "True"):
                findings.append((where, "live gate defaults open via get() fallback"))
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if (isinstance(target, ast.Name)
                        and re.search(r"LIVE|ENABLE|OPEN|ALLOW", target.id, re.I)
                        and isinstance(node.value, ast.Constant)
                        and node.value.value in (1, True, "1", "true", "True")):
                    findings.append((where, "live gate defaults open at assignment"))
    return findings


def _calibration_findings(source, path="tools/g5blackcalibrate.py"):
    findings = []
    try:
        tree = ast.parse(source, filename=path)
    except SyntaxError as exc:
        return [("%s:L%s" % (path, exc.lineno), "cannot parse: %s" % exc.msg)]
    for node in ast.walk(tree):
        where = "%s:L%d" % (path, getattr(node, "lineno", 0))
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] in TRANSPORT_MODULES:
                    findings.append((where, "transport import %s" % alias.name))
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if module.split(".")[0] in TRANSPORT_MODULES:
                findings.append((where, "transport import from %s" % module))
        elif isinstance(node, ast.FunctionDef) or isinstance(node, ast.AsyncFunctionDef):
            defaults = list(node.args.defaults) + [d for d in node.args.kw_defaults if d]
            for default in defaults:
                for part in ast.walk(default):
                    if (isinstance(part, ast.Constant) and isinstance(part.value, str)
                            and re.search(r"mcp|http://|https://|333[0-9]|transport", part.value, re.I)):
                        findings.append((where, "default live transport %r in %s()" %
                                         (part.value, node.name)))
        elif isinstance(node, ast.Call):
            name = ""
            if isinstance(node.func, ast.Name):
                name = node.func.id
            elif isinstance(node.func, ast.Attribute):
                name = node.func.attr
            strings = [arg.value for arg in node.args
                       if isinstance(arg, ast.Constant) and isinstance(arg.value, str)]
            if not any("pokemon-black.json" in value for value in strings):
                continue
            mode = ""
            if len(node.args) > 1 and isinstance(node.args[1], ast.Constant):
                mode = str(node.args[1].value)
            for kw in node.keywords:
                if kw.arg == "mode" and isinstance(kw.value, ast.Constant):
                    mode = str(kw.value.value)
            writes = name in ("write_text", "write_bytes", "dump", "write", "replace")
            writes = writes or (name == "open" and any(ch in mode for ch in "wax+"))
            if writes:
                findings.append((where, "writes readers/pokemon-black.json via %s()" % name))
    return findings


def _input_findings(source, path):
    findings = []
    try:
        tree = ast.parse(source, filename=path)
    except SyntaxError as exc:
        return [("%s:L%s" % (path, exc.lineno), "cannot parse: %s" % exc.msg)]
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        inputs, proofs = [], []
        for sub in ast.walk(node):
            if not isinstance(sub, ast.Call):
                continue
            func = sub.func
            name = (func.id if isinstance(func, ast.Name)
                    else func.attr if isinstance(func, ast.Attribute) else "")
            if name in INPUT_NAMES:
                inputs.append(sub.lineno)
            if name in PROOF_NAMES:
                proofs.append(sub.lineno)
        if inputs and not any(proof < min(inputs) for proof in proofs):
            findings.append(("%s:L%d" % (path, min(inputs)),
                             "%s() emits input before any atomic snapshot proof" % node.name))
    return findings


def _play_files():
    return sorted(path for path in _TOOLS.glob("*.py")
                  if not path.name.startswith("test_") and path.stem not in OFFLINE_ALLOW)


def _black_identity_findings(text, path):
    findings = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if "white.nds" in line or "IRAO" in line or WHITE_SHA1 in line:
            findings.append(("%s:L%d" % (path, lineno), "White identity in a Black artifact"))
    return findings


class BootstrapTests(unittest.TestCase):
    def test_offline_bootstrap_loaded_from_documented_source(self):
        self.assertTrue(_BOOTSTRAP.is_file(), _BOOTSTRAP)
        self.assertTrue(_BOOTSTRAP_NOTE)
        self.assertTrue(_BOOTSTRAP_NOTE.startswith("local") or "fallback" in _BOOTSTRAP_NOTE)
        self.assertEqual(sys.modules["test_00_offline"].__file__, str(_BOOTSTRAP))
        self.assertEqual(test_00_offline._mc.URL, "http://offline.invalid/mcp")

    def test_this_module_imports_bootstrap_before_project_modules(self):
        tree = ast.parse(_text(Path(__file__)))
        project = {"g5version", "g5blackdata", "g5blackmap"}
        first = None
        for node in tree.body:
            names = ([a.name for a in node.names] if isinstance(node, ast.Import)
                     else [node.module or ""] if isinstance(node, ast.ImportFrom) else [])
            if "test_00_offline" in names:
                first = "bootstrap"
                break
            if any(name.split(".")[0] in project for name in names):
                first = "project"
                break
        self.assertEqual(first, "bootstrap", "first project import must be test_00_offline")


class ReaderTemplateTests(unittest.TestCase):
    def test_reader_is_uncalibrated_or_proven_partial_live(self):
        data = json.loads(READER.read_text(encoding="utf-8"))
        problems = _reader_violations(data)
        self.assertEqual(data.get("id"), "pokemon-black")
        self.assertEqual(data.get("gameCode"), "IRBO")
        self.assertEqual(data.get("romSha1"), BLACK_SHA1)
        self.assertEqual(problems, [], "\n".join(problems))

    def test_invented_observation_and_confidence_are_rejected_reproducer(self):
        data = json.loads(json.dumps(json.loads(READER.read_text(encoding="utf-8"))))
        data["observations"] = [{"name": "screen", "address": 0x02000000,
                                 "confidence": 1.0, "values": {"0": "boot"}}]
        problems = _reader_violations(data)
        joined = "\n".join(problems)
        for token in ("forbidden domain claim", "no live evidence note", "fields mismatch"):
            self.assertIn(token, joined, problems)

    def test_wrong_identity_and_missing_fields_are_rejected_reproducer(self):
        base = json.loads(READER.read_text(encoding="utf-8"))
        mutators = (
            ("gameCode must be IRBO", lambda data: data.update(gameCode="IRAO")),
            ("romSha1 must match", lambda data: data.update(romSha1=WHITE_SHA1)),
            ("progress must be present and empty", lambda data: data.update(progress=["badge 1"])),
            ("observationFields mismatch", lambda data: data["observationFields"].update(extra=1)),
            ("observations must be a list", lambda data: data.update(observations={"x": 1})),
            ("provenance must be partial+live", lambda data: data.update(provenance="calibrated")),
        )
        for expected, mutate in mutators:
            with self.subTest(expected=expected):
                candidate = json.loads(json.dumps(base))
                mutate(candidate)
                problems = _reader_violations(candidate)
                self.assertTrue(any(expected in problem for problem in problems), problems)

    def test_uncalibrated_template_claiming_readiness_is_rejected_reproducer(self):
        base = json.loads(READER.read_text(encoding="utf-8"))
        base["provenance"] = "uncalibrated template, ready for play"
        base["observations"] = []
        problems = _reader_violations(base)
        self.assertTrue(any("claims readiness" in problem for problem in problems), problems)

    def test_partial_reader_with_fake_live_note_is_rejected_reproducer(self):
        base = json.loads(json.dumps(json.loads(READER.read_text(encoding="utf-8"))))
        base["observations"][0]["note"] = "LIVE 3336: guessed value, pure guess"
        problems = _reader_violations(base)
        joined = "\n".join(problems)
        self.assertIn("note lacks change/revisit evidence", joined, problems)

    def test_no_current_file_writes_the_reader(self):
        findings = []
        for path in sorted(_TOOLS.glob("*.py")):
            for where, why in _calibration_findings(_text(path), path.name):
                if "pokemon-black.json" in why:
                    findings.append((where, why))
        self.assertEqual(findings, [], _msg("reader writer found", findings))


class LaunchAndGateTests(unittest.TestCase):
    def test_run_sh_is_default_deny_for_live_launch(self):
        findings = _run_sh_findings(_text(RUN_SH))
        self.assertEqual(findings, [], _msg("run.sh enables a live path", findings))

    def test_live_gate_exists_and_denies_unsafe_defaults(self):
        # run.sh is a shell script, reviewed separately by the default-deny test.
        candidates = [p for p in _TOOLS.glob("*.py")
                      if not p.name.startswith("test_")
                      and re.search(r"gate|live|authoriz|play|driver|runner", p.name, re.I)]
        gate_files = [p for p in candidates
                      if re.search(r"gate|live|authoriz", _text(p), re.I)]
        if not gate_files:
            self.fail("FAIL-CLOSED: no Black live gate artifact found; searched %s. "
                      "A default-open gate, WHITE_LIVE_AUTHORIZED acceptance, or port 3335 "
                      "allowance cannot be ruled out." % ", ".join(str(p) for p in candidates))
        findings = []
        for path in gate_files:
            findings.extend(_gate_findings(_text(path), path.name))
        self.assertEqual(findings, [], _msg("unsafe live gate", findings))

    def test_unsafe_gate_pattern_is_detected_reproducer(self):
        source = (
            "def gate():\n"
            "    enabled = os.environ.get('BLACK_LIVE_ENABLED', 1)\n"
            "    if os.environ.get('WHITE_LIVE_AUTHORIZED'):\n"
            "        return True\n"
            "    return 'http://live.local:3335/mcp'\n"
        )
        findings = _gate_findings(source, "fake_gate.py")
        joined = " ".join(why for _where, why in findings)
        for token in ("defaults open", "WHITE_LIVE_AUTHORIZED", "3335"):
            self.assertIn(token, joined, findings)

    def test_safe_denylist_tokens_do_not_trip_the_scanner_reproducer(self):
        source = (
            "FORBIDDEN_OVERRIDES = ('WHITE_LIVE_AUTHORIZED',)\n"
            "RESERVED_PORTS = frozenset({3335})\n"
        )
        self.assertEqual(_gate_findings(source, "deny_gate.py"), [])

    def test_gate_runtime_blocks_default_white_token_and_port_3335(self):
        import black_live_gate as gate
        valid = {}
        for key in gate.REQUIRED_KEYS:
            if key == gate.PORT_KEY:
                valid[key] = "40001"
            elif key == gate.SERIALIZATION_KEY:
                valid[key] = gate.SERIALIZATION_ACK
            elif key == gate.AMBIGUOUS_KEY:
                valid[key] = "true"
            else:
                valid[key] = "1"
        default = gate.check_live_authorization(env={}, config={})
        self.assertFalse(default.ok, default)
        white = gate.check_live_authorization(
            env={"WHITE_LIVE_AUTHORIZED": "1"}, config=dict(valid))
        self.assertFalse(white.ok, white)
        self.assertEqual(white.blocker, "WHITE_LIVE_AUTHORIZED")
        reserved = gate.check_live_authorization(
            env={}, config=dict(valid, **{gate.PORT_KEY: "3335"}))
        self.assertFalse(reserved.ok, reserved)
        self.assertEqual(reserved.blocker, gate.PORT_KEY)


class CalibrationTests(unittest.TestCase):
    def test_calibration_engine_is_reviewable_and_does_not_write_reader(self):
        if not CALIBRATE.is_file():
            self.fail("FAIL-CLOSED: %s absent; cannot prove the calibration engine writes "
                      "readers/pokemon-black.json only after human review." % CALIBRATE)
        findings = [f for f in _calibration_findings(_text(CALIBRATE), CALIBRATE.name)
                    if "pokemon-black.json" in f[1]]
        self.assertEqual(findings, [], _msg("calibration writes the reader", findings))

    def test_calibration_engine_has_no_transport_import_or_default(self):
        if not CALIBRATE.is_file():
            self.fail("FAIL-CLOSED: %s absent; cannot prove no transport import or default "
                      "live transport in the calibration engine." % CALIBRATE)
        findings = [f for f in _calibration_findings(_text(CALIBRATE), CALIBRATE.name)
                    if "transport" in f[1]]
        self.assertEqual(findings, [], _msg("calibration transport", findings))

    def test_calibrate_is_disabled_without_explicit_authorization(self):
        import g5blackcalibrate as cal
        self.assertEqual(cal.MODE, "DISABLED")
        with self.assertRaises(cal.CalibrationDisabled):
            cal.calibrate()

    def test_calibration_and_writer_detectors_are_reproducers(self):
        source = (
            "import mcp_client\n"
            "import json\n"
            "def calibrate(transport='http://live.local:3333/mcp'):\n"
            "    with open('readers/pokemon-black.json', 'w') as handle:\n"
            "        json.dump({}, handle)\n"
        )
        findings = _calibration_findings(source)
        joined = " ".join(why for _where, why in findings)
        self.assertIn("transport import mcp_client", joined, findings)
        self.assertIn("default live transport", joined, findings)
        self.assertIn("writes readers/pokemon-black.json", joined, findings)


class VersionIdentityTests(unittest.TestCase):
    def test_local_roms_are_detected_as_black_and_white(self):
        import g5version
        with BLACK_ROM.open("rb") as handle:
            black_header = handle.read(16)
        with WHITE_ROM.open("rb") as handle:
            white_header = handle.read(16)
        self.assertEqual(black_header[0x0C:0x10], b"IRBO")
        self.assertEqual(white_header[0x0C:0x10], b"IRAO")
        self.assertEqual(g5version.detect(str(BLACK_ROM)), g5version.BLACK)
        self.assertEqual(g5version.detect(str(WHITE_ROM)), g5version.WHITE)

    def test_black_artifacts_declare_irbo_not_irao(self):
        reader = json.loads(READER.read_text(encoding="utf-8"))
        games = json.loads(GAMES.read_text(encoding="utf-8"))
        findings = []
        if reader.get("gameCode") != "IRBO":
            findings.append(("readers/pokemon-black.json", "gameCode is not IRBO"))
        if reader.get("romSha1") != BLACK_SHA1:
            findings.append(("readers/pokemon-black.json", "romSha1 is not the Black dump"))
        if not games.get("games") or games["games"][0].get("gameCode") != "IRBO":
            findings.append(("harness/games_black.json", "profile gameCode is not IRBO"))
        for path in (READER, GAMES, RUN_SH):
            findings.extend(_black_identity_findings(_text(path), path.name))
        self.assertEqual(findings, [], _msg("White identity in Black path", findings))

    def test_white_identity_detector_is_reproducer(self):
        findings = _black_identity_findings(
            'code = "IRAO"\nrom = "rom/white.nds"\nsha = "%s"\n' % WHITE_SHA1, "fake_play.py")
        self.assertEqual(len(findings), 3, findings)


class InputOrderTests(unittest.TestCase):
    def test_no_play_path_emits_input_before_atomic_snapshot_proof(self):
        play_files = _play_files()
        if not play_files:
            self.fail("FAIL-CLOSED: no Black play/driver artifact present in %s (only reviewed "
                      "offline modules remain); cannot prove input is emitted only after an "
                      "atomic snapshot proof." % _TOOLS)
        findings = []
        input_call = re.compile(r"\b(?:%s)\s*\(" % "|".join(sorted(INPUT_NAMES)))
        seen_input = False
        for path in play_files:
            text = _text(path)
            if input_call.search(text):
                seen_input = True
            findings.extend(_input_findings(text, path.name))
        if not seen_input:
            self.fail("FAIL-CLOSED: no input-emitting Black play/driver artifact found; scanned "
                      "%s. A future path could emit input before an atomic snapshot proof, "
                      "so this cannot be reviewed as safe."
                      % ", ".join(path.name for path in play_files))
        self.assertEqual(findings, [], _msg("input before atomic proof", findings))

    def test_input_order_detector_accepts_proof_and_rejects_bare_input(self):
        unsafe = "def turn(client):\n    client.act({'type': 'A'})\n"
        safe = ("def turn(client, cap):\n"
                "    sample = validate_capture(cap)\n"
                "    client.act({'type': 'A'})\n")
        self.assertEqual(len(_input_findings(unsafe, "unsafe.py")), 1)
        self.assertEqual(_input_findings(safe, "safe.py"), [])


if __name__ == "__main__":
    unittest.main()
