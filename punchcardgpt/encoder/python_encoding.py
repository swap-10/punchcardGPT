"""Python-safe IBM 80-column punch card encoding.

This encoding extends the classic IBM 029 keypunch encoding with unique
punch patterns for all Python syntax characters to enable faithful round-trips.
"""

from typing import Final

# Row order from top to bottom on a physical punch card
ROW_NAMES: Final[tuple[str, ...]] = ("12", "11", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9")
ROWS_PER_CARD: Final[int] = 12
COLS_PER_CARD: Final[int] = 80

# Python-safe encoding: every Python syntax char gets a unique pattern
# Based on IBM 029 where possible, extended with unused combinations for collisions
# Row indices: 0=12, 1=11, 2=0, 3=1, 4=2, 5=3, 6=4, 7=5, 8=6, 9=7, 10=8, 11=9

PYTHON_SAFE_ENCODING: Final[dict[str, tuple[int, ...]]] = {
    # Letters A-Z (uppercase) - standard IBM (zone + digit)
    "A": (0, 3),
    "B": (0, 4),
    "C": (0, 5),
    "D": (0, 6),
    "E": (0, 7),
    "F": (0, 8),
    "G": (0, 9),
    "H": (0, 10),
    "I": (0, 11),
    "J": (1, 3),
    "K": (1, 4),
    "L": (1, 5),
    "M": (1, 6),
    "N": (1, 7),
    "O": (1, 8),
    "P": (1, 9),
    "Q": (1, 10),
    "R": (1, 11),
    "S": (2, 4),
    "T": (2, 5),
    "U": (2, 6),
    "V": (2, 7),
    "W": (2, 8),
    "X": (2, 9),
    "Y": (2, 10),
    "Z": (2, 11),
    # Lowercase a-z - distinct from uppercase (zone + 8 + digit = 3 punches)
    "a": (0, 10, 3),
    "b": (0, 10, 4),
    "c": (0, 10, 5),
    "d": (0, 10, 6),
    "e": (0, 10, 7),
    "f": (0, 10, 8),
    "g": (0, 10, 9),
    "h": (0, 10, 3, 11),   # H=(0,10), unique: 4 punches
    "i": (0, 10, 11),
    "j": (1, 10, 3),
    "k": (1, 10, 4),
    "l": (1, 10, 5),
    "m": (1, 10, 6),
    "n": (1, 10, 7),
    "o": (1, 10, 8),
    "p": (1, 10, 9),
    "q": (1, 10, 3, 11),   # Q=(1,10), unique: 4 punches
    "r": (1, 10, 11),
    "s": (2, 10, 4),
    "t": (2, 10, 5),
    "u": (2, 10, 6),
    "v": (2, 10, 7),
    "w": (2, 10, 8),
    "x": (2, 10, 9),
    "y": (2, 10, 3, 11),   # Y=(2,10), unique: 4 punches
    "z": (2, 10, 11),
    # Digits 0-9
    "0": (2,),
    "1": (3,),
    "2": (4,),
    "3": (5,),
    "4": (6,),
    "5": (7,),
    "6": (8,),
    "7": (9,),
    "8": (10,),
    "9": (11,),
    # Space
    " ": (),
    # Python syntax - unique patterns (no collisions)
    # Using 2-3 punch combinations that don't conflict
    ".": (2, 8, 11),   # standard: 0-8-3
    ",": (0, 8, 3),    # standard: 12-8-3
    "-": (11, 3),      # unique: 11-1 (was colliding with 9)
    "+": (0, 8, 4),    # standard: 12-8-4
    "/": (0, 1),       # standard: 12-11
    "=": (1, 8, 6),    # standard: 11-8-6
    "(": (0, 8, 5),    # standard: 12-8-5
    ")": (1, 8, 5),    # standard: 11-8-5
    ":": (2, 8, 3),    # unique: 0-8-1 (was 0-8-2 colliding with W)
    ";": (0, 8, 6),    # standard: 12-8-6
    '"': (1, 8, 7),    # standard: 11-8-7
    "'": (2, 8, 7),    # standard: 0-8-7
    "[": (2, 8, 5),    # standard: 0-8-5
    "]": (2, 5, 9),    # unique: 0-3-7 (was colliding with [)
    "{": (0, 5, 9),    # unique: 12-3-7 (was colliding with ()
    "}": (1, 5, 9),    # unique: 11-3-7 (was colliding with ))
    "<": (0, 8, 11),   # unique: 12-8-3
    ">": (1, 8, 11),   # unique: 11-8-3
    "@": (0, 9, 11),   # unique: 12-9-3
    "#": (0, 8, 2),    # unique: 12-8-2
    "$": (1, 8, 3),    # standard: 11-8-3
    "*": (2, 8, 4),    # standard: 0-8-4
    "%": (0, 8, 9),    # unique: 12-8-9 (was colliding with +)
    "&": (0, 1, 10),   # unique: 12-11-8 (was same as /)
    "!": (1, 8, 2),    # standard: 11-8-2
    "?": (0, 8, 7),    # standard: 12-8-7
    "_": (1, 9, 11),   # unique: 11-9-3 (was colliding with =)
    "|": (2, 9, 11),   # unique: 0-9-3 (was colliding with :)
    "\\": (0, 1, 8),   # unique: 12-11-0
    "^": (0, 2, 11),     # unique: 12-0-0 (was colliding with I)
    "~": (1, 2, 11),     # unique: 11-0-0 (was colliding with R)
    "`": (0, 1, 11),     # unique: 12-11-9 (was colliding with Z)
    # Python-specific control
    # Newline marker - unique pattern for line boundary reconstruction
    # This is inserted as a column between lines to enable faithful round-trip
    "\n": (0, 1, 2, 11),   # unique: 12-11-0-9 (4 punches)
    # Tab expands to spaces in encoder, not encoded as column
}

# Verify no collisions
_ENCODED_PATTERNS: dict[tuple[int, ...], str] = {}
for char, rows in PYTHON_SAFE_ENCODING.items():
    sorted_rows = tuple(sorted(rows))
    if sorted_rows in _ENCODED_PATTERNS:
        raise ValueError(f"Collision: {repr(char)} and {repr(_ENCODED_PATTERNS[sorted_rows])} both map to {sorted_rows}")
    _ENCODED_PATTERNS[sorted_rows] = char

# Reverse mapping (sorted tuple -> char)
PYTHON_SAFE_DECODE: Final[dict[tuple[int, ...], str]] = _ENCODED_PATTERNS