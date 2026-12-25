"""Read-only Gen V ROM version detection from the NDS header game code.

The 4-byte code at offset 0x0C identifies the game: IRBO is Black, IRAO is
White. Nothing else in the file is read, and nothing is ever written back.
"""
GAME_CODE_OFFSET = 0x0C
GAME_CODE_SIZE = 4
_HEADER_SIZE = GAME_CODE_OFFSET + GAME_CODE_SIZE

BLACK = "BLACK"
WHITE = "WHITE"
UNKNOWN = "UNKNOWN"

_GAME_CODES = {b"IRBO": BLACK, b"IRAO": WHITE}


def detect(path):
    """Return BLACK for IRBO, WHITE for IRAO, else UNKNOWN.

    Missing, short and unreadable paths fail closed to UNKNOWN.
    """
    try:
        with open(path, "rb") as handle:
            header = handle.read(_HEADER_SIZE)
    except (OSError, TypeError, ValueError):
        return UNKNOWN
    if len(header) < _HEADER_SIZE:
        return UNKNOWN
    return _GAME_CODES.get(header[GAME_CODE_OFFSET:_HEADER_SIZE], UNKNOWN)
