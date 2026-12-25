"""Read-only, fail-closed gate for any future live Pokemon Black port.

Data-only decision: reads environment/config values, then returns a typed result.
No transport, no endpoint calls, no actions; never opens or touches a live port.
Missing, malformed, conflicting or override-tainted values return BLOCKED.
"""

from dataclasses import dataclass
import os
from typing import Mapping, Optional

SERIALIZATION_ACK = "never-read-memory-concurrent-with-act"

PORT_KEY = "BLACK_LIVE_PORT"
SERIALIZATION_KEY = "BLACK_LIVE_SERIALIZATION_ACK"
STEPS_KEY = "BLACK_LIVE_MAX_STEPS"
TURNS_KEY = "BLACK_LIVE_MAX_TURNS"
ENCOUNTERS_KEY = "BLACK_LIVE_MAX_ENCOUNTERS"
HEALS_KEY = "BLACK_LIVE_MAX_HEALS"
TIMEOUT_KEY = "BLACK_LIVE_TIMEOUT_SECONDS"
AMBIGUOUS_KEY = "BLACK_LIVE_STOP_ON_AMBIGUOUS"

# (source key, echoed result field)
FIELDS = (
    (PORT_KEY, "port"),
    (SERIALIZATION_KEY, "serialization_ack"),
    (STEPS_KEY, "max_steps"),
    (TURNS_KEY, "max_turns"),
    (ENCOUNTERS_KEY, "max_encounters"),
    (HEALS_KEY, "max_heals"),
    (TIMEOUT_KEY, "timeout_seconds"),
    (AMBIGUOUS_KEY, "stop_on_ambiguous"),
)
REQUIRED_KEYS = tuple(key for key, _field in FIELDS)
INT_KEYS = (STEPS_KEY, TURNS_KEY, ENCOUNTERS_KEY, HEALS_KEY, TIMEOUT_KEY)

# Presence of any of these is a failed auth attempt, never a way to grant it.
FORBIDDEN_OVERRIDES = (
    "WHITE_LIVE_AUTHORIZED",
    "BLACK_LIVE_AUTHORIZED",
    "LIVE_AUTHORIZED",
    "MCP_LIVE_AUTHORIZED",
    "BLACK_LIVE_FORCE",
    "BLACK_LIVE_BYPASS",
    "BLACK_LIVE_UNSAFE",
)

# 3333 main, 3334 Zelda, 3335 White live: none is an isolated Black port.
RESERVED_PORTS = frozenset({3333, 3334, 3335})
TRUE_TOKENS = frozenset({"1", "true", "yes", "on"})


@dataclass(frozen=True)
class GateResult:
    ok: bool
    blocker: Optional[str]
    reason: str
    port: Optional[int] = None
    serialization_ack: Optional[str] = None
    max_steps: Optional[int] = None
    max_turns: Optional[int] = None
    max_encounters: Optional[int] = None
    max_heals: Optional[int] = None
    timeout_seconds: Optional[int] = None
    stop_on_ambiguous: Optional[bool] = None

    def caps(self):
        """Echo the exact values the gate decided on."""
        return {field: getattr(self, field) for _key, field in FIELDS}


def _positive_int(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        number = value
    elif isinstance(value, str):
        text = value.strip()
        if not text.isascii() or not text.isdigit():
            return None
        number = int(text)
    else:
        return None
    return number if number > 0 else None


def _is_true(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().casefold() in TRUE_TOKENS
    return False


def check_live_authorization(env: Optional[Mapping] = None,
                             config: Optional[Mapping] = None) -> GateResult:
    """Return a bounded-live decision. Defaults to blocked; never opens anything."""
    env = os.environ if env is None else env
    config = {} if config is None else config
    values = {field: None for _key, field in FIELDS}

    def blocked(key, reason):
        return GateResult(ok=False, blocker=key, reason=reason, **values)

    for name in FORBIDDEN_OVERRIDES:
        if name in env or name in config:
            return blocked(name, "forbidden override present; it cannot grant live access")

    raw = {}
    for key in REQUIRED_KEYS:
        in_config = key in config
        in_env = key in env
        if not in_config and not in_env:
            return blocked(key, "%s is required; absent means blocked" % key)
        if in_config and in_env and config[key] != env[key]:
            return blocked(key, "%s conflicts between config and environment" % key)
        raw[key] = config[key] if in_config else env[key]

    port = _positive_int(raw[PORT_KEY])
    if port is None or port > 65535 or port in RESERVED_PORTS:
        return blocked(PORT_KEY, "port must be 1..65535 and isolated; reserved ports are blocked")
    values["port"] = port

    ack = raw[SERIALIZATION_KEY]
    if not isinstance(ack, str) or ack.strip().casefold() != SERIALIZATION_ACK:
        return blocked(SERIALIZATION_KEY,
                       "serialization acknowledgment must be exactly %s" % SERIALIZATION_ACK)
    values["serialization_ack"] = ack

    for key in INT_KEYS:
        number = _positive_int(raw[key])
        if number is None:
            return blocked(key, "%s must be a positive integer; zero, negative and non-int are blocked" % key)
        values[dict(FIELDS)[key]] = number

    if not _is_true(raw[AMBIGUOUS_KEY]):
        return blocked(AMBIGUOUS_KEY, "stop_on_ambiguous must be explicitly true")
    values["stop_on_ambiguous"] = True

    summary = " ".join("%s=%s" % (field, values[field]) for _key, field in FIELDS)
    return GateResult(ok=True, blocker=None,
                      reason="AUTHORIZED (read-only decision): " + summary, **values)
