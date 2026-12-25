#!/usr/bin/env python3
"""Typed, read-only White (IRAO) -> Black (IRBO) address/symbol map.

Purpose: the repo's decoders (g5battlekind.py, g5events.py, gen5ram.py,
g5items.py, g5rom.py) are written for White. This module maps the White facts
they use to Black facts, without ever treating a White address as a Black one.

White-side facts are read from the sibling White decoder sources. Black-side
facts are read only from /tmp/aletheia text records:
  layout/function_addrs.tsv          (region, address, name, file)
  docs/restructure/white_diff.tsv    (region, black_address, white_address, ...)
  src/game/version.h                 (PM_VERSION_BW(black, white) constants)

Every mapped function address comes from a function_addrs.tsv record, is
cross-checked against white_diff.tsv for the White address, and cites the
decomp source file. Anything without Black proof is BLOCKED with
black_address=None; a White value is never copied into a Black slot.

Offline by construction: no emulator, controller, live RAM, ROM, save, port,
network, cheat, build or game process is touched. Nothing is written.
"""
import ast
import csv
import json
import re
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Optional

ALETHEIA = Path("/tmp/aletheia")
FUNCTION_ADDRS_TSV = ALETHEIA / "layout" / "function_addrs.tsv"
WHITE_DIFF_TSV = ALETHEIA / "docs" / "restructure" / "white_diff.tsv"
MATCHED_ROOT = ALETHEIA / "layout" / "matched"
VERSION_H = ALETHEIA / "src" / "game" / "version.h"

_REPO = Path(__file__).resolve().parent.parent
WHITE_TOOLS = _REPO.parent / "pokemon-white" / "tools"

MAPPED = "MAPPED"
UNKNOWN = "UNKNOWN"
BLOCKED = "BLOCKED"
_STATUSES = frozenset((MAPPED, UNKNOWN, BLOCKED))

FUNCTION = "FUNCTION"
ROOT = "ROOT"
DATA = "DATA"
CONSTANT = "CONSTANT"
FILE_ID = "FILE_ID"
_KINDS = frozenset((FUNCTION, ROOT, DATA, CONSTANT, FILE_ID))

RAM_LOW = 0x02000000
RAM_HIGH = 0x023FFFFF


class MapError(RuntimeError):
    """Decomp records are missing, malformed, or inconsistent."""


class UnmappedError(LookupError):
    """A row with no proven Black address was used as if it had one."""


@dataclass(frozen=True)
class FunctionRecord:
    region: str
    address: int
    address_text: str
    source: str


@dataclass(frozen=True)
class Spec:
    """White-side fact to resolve. No Black value is stored here."""

    key: str
    group: str
    kind: str
    white_symbol: str
    white_file: str
    white_address: Optional[int] = None
    decomp_name: Optional[str] = None
    white_value: Optional[str] = None
    note: str = ""


@dataclass(frozen=True)
class MapRow:
    key: str
    group: str
    kind: str
    status: str
    white_symbol: str
    white_file: str
    white_address: Optional[int] = None
    white_value: Optional[str] = None
    decomp_name: Optional[str] = None
    black_address: Optional[int] = None
    black_value: Optional[str] = None
    decomp_source: str = ""
    evidence: str = ""
    note: str = ""

    @property
    def mapped(self):
        return self.status == MAPPED


def _read_tsv(path):
    try:
        with path.open(encoding="utf-8") as handle:
            for row in csv.DictReader(handle, delimiter="\t"):
                yield row
    except OSError as exc:
        raise MapError("cannot read %s" % path) from exc


def load_function_records():
    """name -> FunctionRecord list, straight from layout/function_addrs.tsv."""
    out = {}
    for row in _read_tsv(FUNCTION_ADDRS_TSV):
        name = (row.get("name") or "").strip()
        text = (row.get("address") or "").strip()
        try:
            address = int(text, 16)
        except ValueError:
            continue
        if not name:
            continue
        out.setdefault(name, []).append(FunctionRecord(
            (row.get("region") or "").strip(), address, text,
            (row.get("file") or "").strip()))
    if not out:
        raise MapError("no function records in %s" % FUNCTION_ADDRS_TSV)
    return out


def load_white_diff():
    """White address -> set of Black addresses, from white_diff.tsv."""
    out = {}
    for row in _read_tsv(WHITE_DIFF_TSV):
        try:
            white = int((row.get("white_address") or "").strip(), 16)
            black = int((row.get("black_address") or "").strip(), 16)
        except ValueError:
            continue
        out.setdefault(white, set()).add(black)
    if not out:
        raise MapError("no rows in %s" % WHITE_DIFF_TSV)
    return out


def load_version_constants():
    """name -> (black, white) text from version.h PM_VERSION_BW defines."""
    try:
        text = VERSION_H.read_text(encoding="utf-8")
    except OSError as exc:
        raise MapError("cannot read %s" % VERSION_H) from exc
    pattern = re.compile(
        r"^\s*#define\s+([A-Za-z_][A-Za-z0-9_]*)\s+"
        r"PM_VERSION_BW\(\s*([^,]+?)\s*,\s*([^)]+?)\s*\)", re.M)
    return {m.group(1): (m.group(2).strip(), m.group(3).strip())
            for m in pattern.finditer(text)}


def _decoder_literal(filename, varname):
    """Read a top-level literal from a White decoder source, without importing it."""
    try:
        tree = ast.parse((WHITE_TOOLS / filename).read_text(encoding="utf-8"),
                         filename=filename)
    except (OSError, SyntaxError, UnicodeError):
        return None
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        if any(isinstance(t, ast.Name) and t.id == varname for t in node.targets):
            try:
                return ast.literal_eval(node.value)
            except (ValueError, TypeError):
                return None
    return None


def find_matched_record(decomp_name, black_address):
    """First matched JSON record proving (name, Black address), or None.

    Packet file names carry the address, so only a few files are opened.
    """
    token = format(black_address, "08X")
    if not MATCHED_ROOT.is_dir():
        return None
    for path in sorted(MATCHED_ROOT.rglob("*%s*.json" % token)):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, UnicodeError):
            continue
        for fn in data.get("functions", []):
            text = fn.get("address") or ""
            try:
                address = int(text, 16)
            except ValueError:
                continue
            if fn.get("name") == decomp_name and address == black_address:
                return (path.relative_to(ALETHEIA).as_posix(),
                        fn.get("source", ""), fn.get("status", ""))
    return None


# Symbol-level decomp dependencies of decoder logic. These have no literal
# White address in the decoders, so they carry no white_address.
_ACCESSORS = (
    ("GAMESYSTEM_GetGameData", "GAME_DATA", "gen5ram.py"),
    ("GAMESYSTEM_GetFieldMap", "GAME_DATA", "gen5ram.py"),
    ("GAME_DATA_GetPlayerPosition", "POSITION", "gen5ram.py"),
    ("GAME_DATA_SetPlayerPosition", "POSITION", "gen5ram.py"),
    ("GAME_DATA_GetEventWork", "EVENT_WORK", "g5events.py"),
    ("GAME_DATA_GetEventWorkFromSave", "EVENT_WORK", "g5events.py"),
    ("ZONEDATA_GetEventWorkAddress", "EVENT_WORK", "g5events.py"),
    ("ZONEDATA_InitEventWork", "EVENT_WORK", "g5events.py"),
    ("ZONEDATA_GetEventWorkSize", "EVENT_WORK", "g5events.py"),
    ("ZONEDATA_ClearEventWorkRange", "EVENT_WORK", "g5events.py"),
    ("ZONEDATA_GetEncountId", "ENCOUNTER", "g5events.py"),
    ("MISC_GetBadge", "BADGE", "gen5ram.py"),
    ("MISC_SetBadge", "BADGE", "gen5ram.py"),
    ("SCRCMD_WORK_CmdGetBadgeCount", "BADGE", "gen5ram.py"),
    ("BTL_MAIN_GetBadgeCount", "BADGE", "gen5ram.py"),
    ("MYITEM_SAVEDATA_GetPocket", "ITEM", "g5items.py"),
    ("MYITEM_SAVEDATA_GetPocketOfItem", "ITEM", "g5items.py"),
    ("MYITEM_SAVEDATA_GetItemQuantity", "ITEM", "g5items.py"),
    ("MYITEM_SAVEDATA_CanAddItem", "ITEM", "g5items.py"),
    ("GAME_DATA_GetItemUseWork", "ITEM", "g5items.py"),
    ("FILE_UTIL_GetItemCount", "ITEM", "g5items.py"),
    ("FILE_UTIL_GetItemParam", "ITEM", "g5items.py"),
    ("FILE_UTIL_GetItemRecordParam", "ITEM", "g5items.py"),
)

# White RAM/data constants: no matched Black function or data record proves
# them, so they are BLOCKED rather than shifted by a guessed offset.
_DATA = (
    ("GAME_SYSTEM_GLOBAL", "GAME_DATA"),
    ("SAVE_CONTROL", "EVENT_WORK"),
    ("PARTY_COUNT", "GAME_DATA"),
    ("PARTY_MONS", "GAME_DATA"),
    ("PLAYER_NAME", "GAME_DATA"),
    ("MONEY", "GAME_DATA"),
    ("BADGES", "BADGE"),
    ("BAG_ITEMS", "ITEM"),
    ("BAG_KEY", "ITEM"),
    ("BAG_TMHM", "ITEM"),
    ("BAG_MEDICINE", "ITEM"),
    ("BAG_BERRIES", "ITEM"),
    ("FACING", "POSITION"),
    ("REPEL_STEPS", "POSITION"),
    ("ZONE_ID", "POSITION"),
    ("PARENT_ZONE", "POSITION"),
    ("MAP_POS", "POSITION"),
    ("MESSAGE_TEXT", "GAME_DATA"),
    ("EVENT_SCRIPT", "EVENT_WORK"),
    ("EVENT_FIELD_MENU", "EVENT_WORK"),
    ("EVENT_REPORT", "EVENT_WORK"),
    ("BATTLE_STATUS", "BATTLE_DATA"),
    ("BATTLE_SERVER_SELECT_COMMANDS", "BATTLE_DATA"),
    ("BATTLE_SERVER_WAIT_END", "BATTLE_DATA"),
    ("BTL_CLIENT_STEP_GIVE_EXP", "BATTLE_DATA"),
    ("BTLV_SCU_STEP_BALL_WINDOW_OPEN", "BATTLE_DATA"),
    ("BTLV_SCU_STEP_BALL_WINDOW_REFRESH", "BATTLE_DATA"),
    ("BTLV_SCU_STEP_BALL_WINDOW_CLOSE", "BATTLE_DATA"),
)

_VERSION_NAMES = (
    "PM_VERSION_ID", "MSG_PROFANITY_NOTICE", "PM_VERSION_BIT",
    "PM_VERSION_MASK", "PM_VERSION_LEGEND_SPECIES",
)

_ROM_FILE_IDS = ("FILE_MAPS", "FILE_MATRICES", "FILE_HEADERS")


def _build_specs():
    specs = []
    battle = _decoder_literal("g5battlekind.py", "WHITE_MATCHED_ADDRESSES") or {}
    for name, address in sorted(battle.items()):
        if name.startswith("FIELD_ENCOUNT") or name in (
                "EVENT_BATTLE_CreateEncounterTask",
                "FLD_BTL_INST_TOOL_CreateBtlSetup"):
            group = "ENCOUNTER"
        elif name.startswith("BTL_SETUP"):
            group = "BATTLE_SETUP"
        else:
            group = "BATTLE"
        specs.append(Spec(
            key=name, group=group, kind=FUNCTION, white_symbol=name,
            white_file="g5battlekind.py", white_address=address,
            decomp_name=name,
            note="White address from g5battlekind.WHITE_MATCHED_ADDRESSES"))

    root = _decoder_literal("g5battlekind.py", "BATTLE_EFFECT_GLOBAL")
    specs.append(Spec(
        key="gBtlvEff", group="BATTLE_ROOT", kind=ROOT,
        white_symbol="BATTLE_EFFECT_GLOBAL", white_file="g5battlekind.py+gen5ram.py",
        white_address=root,
        note="White root only; no matched Black global or function record; "
             "Black address would be a guess"))

    for name, group in _DATA:
        specs.append(Spec(
            key=name, group=group, kind=DATA, white_symbol=name,
            white_file="gen5ram.py", white_address=_decoder_literal("gen5ram.py", name),
            note="White RAM/data constant; no Black proof in matched records"))

    for name, group, white_file in _ACCESSORS:
        specs.append(Spec(
            key=name, group=group, kind=FUNCTION, white_symbol=name,
            white_file=white_file, decomp_name=name,
            note="symbol-level dependency of %s; no literal White address" % white_file))

    for name in _VERSION_NAMES:
        specs.append(Spec(
            key=name, group="VERSION_CONSTANT", kind=CONSTANT, white_symbol=name,
            white_file="src/game/version.h"))

    for name in _ROM_FILE_IDS:
        value = _decoder_literal("g5rom.py", name)
        specs.append(Spec(
            key=name, group="ROM_FILE_ID", kind=FILE_ID, white_symbol=name,
            white_file="g5rom.py",
            white_value=None if value is None else str(value),
            note="White IRAO FAT id; no Black ROM-layout proof"))
    return specs


def validate_row(row):
    """Reject malformed rows; called for every built row and by tests."""
    if not isinstance(row, MapRow):
        raise TypeError("row must be MapRow")
    if row.status not in _STATUSES:
        raise ValueError("bad status %r" % row.status)
    if row.kind not in _KINDS:
        raise ValueError("bad kind %r" % row.kind)
    if not row.key or not row.group or not row.white_file or not row.white_symbol:
        raise ValueError("row missing identity fields")
    for address in (row.white_address, row.black_address):
        if address is not None and not (RAM_LOW <= address <= RAM_HIGH):
            raise ValueError("address outside ARM9 RAM window: %r" % address)
    if row.status == MAPPED:
        if row.kind == FUNCTION and (row.black_address is None or
                                     not row.decomp_source or not row.evidence):
            raise ValueError("mapped function lacks proven Black address/source")
        if row.kind == CONSTANT and (row.black_value is None or
                                     row.white_value is None or not row.evidence):
            raise ValueError("mapped constant lacks both values")
    else:
        if row.black_address is not None or row.black_value is not None:
            raise ValueError("unmapped row carries a Black value")


def build_rows():
    """Resolve every Spec against real decomp records into frozen MapRows."""
    records = load_function_records()
    diff = load_white_diff()
    versions = load_version_constants()
    rows = []
    for spec in _build_specs():
        status, black_address, black_value = BLOCKED, None, None
        white_value = spec.white_value
        decomp_source, evidence, note = "", "", spec.note

        if spec.kind == CONSTANT:
            pair = versions.get(spec.white_symbol)
            if pair:
                status = MAPPED
                black_value, white_value = pair
                decomp_source = "src/game/version.h"
                evidence = ("src/game/version.h:#define %s PM_VERSION_BW(%s, %s)"
                            % (spec.white_symbol, black_value, white_value))
                note = note or "Black value first in PM_VERSION_BW"
            else:
                note = note + "; no PM_VERSION_BW define in version.h"

        elif spec.decomp_name:
            found = sorted(records.get(spec.decomp_name, ()),
                           key=lambda r: (r.region, r.address))
            if found:
                rec = found[0]
                black_address = rec.address
                decomp_source = rec.source
                evidence = ("layout/function_addrs.tsv:%s@%s (%s)"
                            % (spec.decomp_name, rec.address_text, rec.region))
                if spec.white_address is not None:
                    blacks = diff.get(spec.white_address, frozenset())
                    if blacks:
                        if black_address not in blacks:
                            status = BLOCKED
                            black_address = None
                            evidence = ("docs/restructure/white_diff.tsv:%08X has no "
                                        "%s Black address" % (spec.white_address,
                                                              spec.decomp_name))
                            note = note + "; white_diff disagrees with function_addrs.tsv"
                        else:
                            status = MAPPED
                            evidence += ("; docs/restructure/white_diff.tsv:%08X->%08X"
                                         % (spec.white_address, black_address))
                    else:
                        status = MAPPED
                        note = note + "; no white_diff row for this White address"
                else:
                    status = MAPPED
            else:
                note = note + "; no Black function record for %s" % spec.decomp_name

        row = MapRow(
            key=spec.key, group=spec.group, kind=spec.kind, status=status,
            white_symbol=spec.white_symbol, white_file=spec.white_file,
            white_address=spec.white_address, white_value=white_value,
            decomp_name=spec.decomp_name, black_address=black_address,
            black_value=black_value, decomp_source=decomp_source,
            evidence=evidence, note=note)
        validate_row(row)
        rows.append(row)
    return tuple(rows)


def require_black(row):
    """Return a proven Black address or raise; never fall back to White."""
    if (row.kind != FUNCTION or row.status != MAPPED or row.black_address is None):
        raise UnmappedError("%s: no proven Black address (%s: %s)"
                            % (row.key, row.status, row.note))
    return row.black_address


class BlackMap:
    """Immutable key -> MapRow lookup; frozen rows behind a read-only proxy."""

    __slots__ = ("_rows", "_by_key")

    def __init__(self, rows):
        self._rows = tuple(rows)
        self._by_key = MappingProxyType({row.key: row for row in self._rows})

    @property
    def rows(self):
        return self._rows

    @property
    def by_key(self):
        return self._by_key

    def get(self, key):
        return self._by_key.get(key)

    def black(self, key):
        row = self._by_key.get(key)
        if row is None:
            raise KeyError(key)
        return require_black(row)

    def __contains__(self, key):
        return key in self._by_key


ROWS = build_rows()
MAP = BlackMap(ROWS)
WHITE_ADDRESSES = frozenset(
    row.white_address for row in ROWS if row.white_address is not None)


def black(key):
    """Module-level convenience: proven Black address for a mapped function."""
    return MAP.black(key)
