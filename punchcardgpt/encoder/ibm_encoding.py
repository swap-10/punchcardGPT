"""IBM 80-column punch card encoding.

Classic 12-row encoding (12, 11, 0, 1-9) with EBCDIC-style character mapping.
Each character maps to a 12-bit column pattern.
"""

from dataclasses import dataclass
from typing import Final

from .python_encoding import (
    COLS_PER_CARD,
    PYTHON_SAFE_DECODE,
    PYTHON_SAFE_ENCODING,
    ROW_NAMES,
    ROWS_PER_CARD,
)

# Use Python-safe encoding for faithful round-trips
EBCDIC_ENCODING: Final[dict[str, tuple[int, ...]]] = PYTHON_SAFE_ENCODING
_DECODE_MAP: dict[tuple[int, ...], str] = PYTHON_SAFE_DECODE
EBCDIC_TO_CHAR: dict[tuple[int, ...], str] = PYTHON_SAFE_DECODE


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
        """Encode a line of text into columns (without padding).

        Tabs are expanded to spaces. Returns only the encoded columns for the line.
        """
        # Expand tabs
        expanded = line.expandtabs(self.tab_width)
        cols = [self.encode_char(c) for c in expanded]
        return cols

    def encode_text(self, text: str) -> list[list[tuple[bool, ...]]]:
        """Encode multi-line text into a list of cards (each card = 80 columns).

        Packs multiple lines into each card up to 80 columns.
        Inserts a newline marker column between lines for faithful round-trip.
        Long lines are split across cards.
        """
        lines = text.splitlines()
        cards = []
        current_card: list[tuple[bool, ...]] = []
        newline_marker = self.encode_char("\n")

        def add_to_card(cols: list[tuple[bool, ...]]) -> None:
            """Add columns to current card, splitting across cards if needed."""
            nonlocal current_card
            for col in cols:
                if len(current_card) >= COLS_PER_CARD:
                    # Pad and finalize current card
                    while len(current_card) < COLS_PER_CARD:
                        current_card.append(self.encode_char(" "))
                    cards.append(current_card)
                    current_card = []
                current_card.append(col)

        for line_idx, line in enumerate(lines):
            # Encode line + newline marker (except for last line)
            encoded_line = self.encode_line(line)
            if line_idx < len(lines) - 1:
                encoded_line.append(newline_marker)

            add_to_card(encoded_line)

        # Pad and finalize last card
        if current_card:
            while len(current_card) < COLS_PER_CARD:
                current_card.append(self.encode_char(" "))
            cards.append(current_card)

        return cards


def decode_column(column: tuple[bool, ...]) -> str:
    """Decode a 12-bit column back to a character (best effort)."""
    punched = tuple(i for i, punched in enumerate(column) if punched)
    return _DECODE_MAP.get(punched, "?")


def decode_columns(columns: tuple[tuple[bool, ...], ...]) -> str:
    """Decode multiple columns back to text, preserving newline markers."""
    return "".join(decode_column(col) for col in columns)


def decode_card(card: list[tuple[bool, ...]]) -> str:
    """Decode a full card back to text, preserving newline markers."""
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