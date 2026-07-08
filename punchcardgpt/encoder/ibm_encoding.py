"""IBM 80-column punch card encoding.

Classic 12-row encoding (12, 11, 0, 1-9) with EBCDIC-style character mapping.
Each character maps to a 12-bit column pattern.
"""

from dataclasses import dataclass
from typing import Final

# Row order from top to bottom on a physical punch card
ROW_NAMES: Final[tuple[str, ...]] = ("12", "11", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9")
ROWS_PER_CARD: Final[int] = 12
COLS_PER_CARD: Final[int] = 80

# EBCDIC punch card encoding: character -> set of rows that are punched
# Row indices: 0=12, 1=11, 2=0, 3=1, ..., 11=9
EBCDIC_ENCODING: Final[dict[str, tuple[int, ...]]] = {
    # Letters A-Z (uppercase)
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
    # Lowercase a-z (same as uppercase for punch cards historically)
    "a": (0, 3),
    "b": (0, 4),
    "c": (0, 5),
    "d": (0, 6),
    "e": (0, 7),
    "f": (0, 8),
    "g": (0, 9),
    "h": (0, 10),
    "i": (0, 11),
    "j": (1, 3),
    "k": (1, 4),
    "l": (1, 5),
    "m": (1, 6),
    "n": (1, 7),
    "o": (1, 8),
    "p": (1, 9),
    "q": (1, 10),
    "r": (1, 11),
    "s": (2, 4),
    "t": (2, 5),
    "u": (2, 6),
    "v": (2, 7),
    "w": (2, 8),
    "x": (2, 9),
    "y": (2, 10),
    "z": (2, 11),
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
    # Special characters (common IBM 029 keypunch codes)
    " ": (),  # blank column
    ".": (2, 8, 11),  # 0-8-3
    ",": (0, 8, 3),  # 12-8-3
    "-": (11,),  # 11 punch only
    "+": (0, 8, 4),  # 12-8-4
    "/": (0, 1),  # 12-11
    "=": (1, 8, 6),  # 11-8-6
    "(": (0, 8, 5),  # 12-8-5
    ")": (1, 8, 5),  # 11-8-5
    ":": (2, 8, 2),  # 0-8-2
    ";": (0, 8, 6),  # 12-8-6
    '"': (1, 8, 7),  # 11-8-7
    "'": (2, 8, 7),  # 0-8-7
    "<": (0, 8, 4),  # 12-8-4 (same as +)
    ">": (1, 8, 4),  # 11-8-4
    "@": (1, 8, 4),  # 11-8-4
    "#": (0, 8, 3),  # 12-8-3 (same as ,)
    "$": (1, 8, 3),  # 11-8-3
    "*": (2, 8, 4),  # 0-8-4
    "%": (0, 8, 4),  # 12-8-4 (same as +)
    "&": (0, 1),  # 12-11 (same as /)
    "!": (1, 8, 2),  # 11-8-2
    "?": (0, 8, 7),  # 12-8-7
    "[": (2, 8, 5),  # 0-8-5
    "]": (1, 8, 5),  # 11-8-5
    "{": (0, 8, 5),  # 12-8-5
    "}": (1, 8, 5),  # 11-8-5
    "|": (2, 8, 2),  # 0-8-2 (same as :)
    "\\": (0, 8, 6),  # 12-8-6 (same as ;)
    "^": (0, 11),  # 12-11
    "~": (1, 11),  # 11-0
    "`": (2, 11),  # 0-11
    "_": (1, 8, 6),  # 11-8-6 (same as =)
    # Python-specific
    "\n": (),  # newline - handled by line structure
    "\t": (),  # tab - expand to spaces
}

# Reverse mapping for decoding (first match wins)
_DECODE_MAP: dict[tuple[int, ...], str] = {}
for char, rows in EBCDIC_ENCODING.items():
    if rows not in _DECODE_MAP:
        _DECODE_MAP[rows] = char


@dataclass(frozen=True, slots=True)
class IBMCardEncoder:
    """Encodes text into IBM 80-column punch card columns."""

    tab_width: int = 4

    def encode_char(self, char: str) -> tuple[bool, ...]:
        """Encode a single character as 12-bit column pattern.

        Returns tuple of 12 bools (True = punched hole).
        """
        if char not in EBCDIC_ENCODING:
            # Unknown char: encode as blank (could also raise)
            char = " "
        punched_rows = EBCDIC_ENCODING[char]
        return tuple(i in punched_rows for i in range(ROWS_PER_CARD))

    def encode_line(self, line: str) -> list[tuple[bool, ...]]:
        """Encode a line of text into up to 80 columns.

        Tabs are expanded to spaces. Lines longer than 80 chars are truncated
        (caller should handle continuation).
        """
        # Expand tabs
        expanded = line.expandtabs(self.tab_width)
        # Truncate or pad to 80 columns
        cols = []
        for i in range(COLS_PER_CARD):
            if i < len(expanded):
                cols.append(self.encode_char(expanded[i]))
            else:
                cols.append(self.encode_char(" "))
        return cols

    def encode_text(self, text: str) -> list[list[tuple[bool, ...]]]:
        """Encode multi-line text into a list of cards (each card = 80 columns).

        Packs multiple lines into each card up to 80 columns.
        Lines that exceed remaining space on a card continue on the next card.
        """
        lines = text.splitlines()
        cards = []
        current_card: list[tuple[bool, ...]] = []
        current_card_cols = 0

        for line in lines:
            encoded_line = self.encode_line(line)
            line_len = len(encoded_line)

            # If line doesn't fit in remaining space, finish current card and start new
            if current_card_cols + line_len > COLS_PER_CARD:
                # Pad current card to 80 columns
                while len(current_card) < COLS_PER_CARD:
                    current_card.append(self.encode_char(" "))
                cards.append(current_card)
                current_card = []
                current_card_cols = 0

            current_card.extend(encoded_line)
            current_card_cols += line_len

        # Don't forget the last card
        if current_card:
            while len(current_card) < COLS_PER_CARD:
                current_card.append(self.encode_char(" "))
            cards.append(current_card)

        return cards


def decode_column(column: tuple[bool, ...]) -> str:
    """Decode a 12-bit column back to a character (best effort)."""
    punched = tuple(i for i, punched in enumerate(column) if punched)
    return _DECODE_MAP.get(punched, "?")


def decode_card(card: list[tuple[bool, ...]]) -> str:
    """Decode a full card back to text."""
    return "".join(decode_column(col) for col in card).rstrip()


# Convenience functions
def encode_char(char: str) -> tuple[bool, ...]:
    """Encode a single character using the default encoder."""
    return _DEFAULT_ENCODER.encode_char(char)


def encode_line(line: str) -> list[tuple[bool, ...]]:
    """Encode a line using the default encoder."""
    return _DEFAULT_ENCODER.encode_line(line)


def encode_text(text: str) -> list[list[tuple[bool, ...]]]:
    """Encode text using the default encoder."""
    return _DEFAULT_ENCODER.encode_text(text)


# Default encoder instance
_DEFAULT_ENCODER = IBMCardEncoder()
