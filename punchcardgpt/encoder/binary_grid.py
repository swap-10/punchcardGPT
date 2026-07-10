"""Binary grid representation for punch card decks.

Provides deterministic encoding/decoding of punch card decks to/from
a text-based binary grid format (0/1 matrix) for reliable round-tripping.
"""

import json
from pathlib import Path

from ..encoder import CardDeck, PunchCard

# Binary grid representation constants
CARD_SEPARATOR = "===\n"
ROW_SEPARATOR = "\n"
VALUE_PUNCHED = "1"
VALUE_BLANK = "0"


def deck_to_binary_grid(deck: CardDeck) -> str:
    """Encode a CardDeck as a binary grid text string.

    Format:
    - Header line: JSON metadata
    - Each card: 12 rows (top to bottom: 12,11,0,1-9), 80 columns each
    - Cards separated by "===" line
    - Within card: rows separated by newline, columns as 0/1 chars
    """
    lines = []

    # Metadata header
    meta = {
        "source_file": deck.source_file,
        "total_chars": deck.total_chars,
        "encoding": deck.encoding,
        "card_count": deck.card_count,
    }
    lines.append(json.dumps(meta))
    lines.append("")  # Empty line separator

    for card in deck.cards:
        # Per-card metadata
        card_meta = {
            "card_number": card.card_number,
            "source_line_range": list(card.source_line_range),
        }
        lines.append(json.dumps(card_meta))

        # Binary grid: 12 rows × 80 columns
        for row_idx in range(12):
            row_data = []
            for col_idx in range(80):
                punched = card.columns[col_idx][row_idx]
                row_data.append(VALUE_PUNCHED if punched else VALUE_BLANK)
            lines.append("".join(row_data))

        # Card separator (except last)
        if card != deck.cards[-1]:
            lines.append(CARD_SEPARATOR.strip())

    return "\n".join(lines)


def binary_grid_to_deck(grid_text: str) -> CardDeck:
    """Decode a CardDeck from a binary grid text string."""
    lines = grid_text.strip().split("\n")

    # Parse header metadata
    meta = json.loads(lines[0])
    line_idx = 2  # Skip header and empty line

    cards = []

    while line_idx < len(lines):
        # Skip empty lines
        while line_idx < len(lines) and lines[line_idx].strip() == "":
            line_idx += 1
        if line_idx >= len(lines):
            break

        # Parse card metadata
        card_meta = json.loads(lines[line_idx])
        line_idx += 1

        # Parse 12 rows × 80 columns
        columns = []
        for col_idx in range(80):
            col_data = []
            for row_idx in range(12):
                if line_idx >= len(lines):
                    raise ValueError("Unexpected end of grid data")
                row = lines[line_idx]
                if len(row) != 80:
                    raise ValueError(f"Row {row_idx} has {len(row)} columns, expected 80")
                col_data.append(row[col_idx] == VALUE_PUNCHED)
                line_idx += 1
            columns.append(tuple(col_data))

        # Create PunchCard
        card = PunchCard(
            columns=tuple(columns),
            card_number=card_meta["card_number"],
            source_line_range=tuple(card_meta["source_line_range"]),
        )
        cards.append(card)

        # Skip card separator
        while line_idx < len(lines) and lines[line_idx].strip() == CARD_SEPARATOR.strip():
            line_idx += 1

    return CardDeck(
        cards=tuple(cards),
        source_file=meta["source_file"],
        total_chars=meta["total_chars"],
        encoding=meta["encoding"],
    )


def save_binary_grid(deck: CardDeck, path: Path) -> None:
    """Save deck as binary grid to file."""
    grid_text = deck_to_binary_grid(deck)
    path.write_text(grid_text)


def load_binary_grid(path: Path) -> CardDeck:
    """Load deck from binary grid file."""
    grid_text = path.read_text()
    return binary_grid_to_deck(grid_text)


def deck_to_source_text(deck: CardDeck) -> str:
    """Reconstruct source text from a CardDeck by decoding the binary grid.

    Uses the encoder's decode logic to convert each column back to characters.
    """
    from ..encoder.ibm_encoding import decode_card

    lines_by_card = []
    for card in deck.cards:
        # Decode the full card to text
        card_text = decode_card([list(col) for col in card.columns])
        lines_by_card.append(card_text)

    # Combine and clean up
    full_text = "".join(lines_by_card)
    # Split by card boundaries and reconstruct lines
    return full_text.rstrip()


def reconstruct_source(deck: CardDeck) -> str:
    """Reconstruct the original source text from a deck.

    This decodes each card's binary grid back to characters and reassembles lines.
    """
    from ..encoder.ibm_encoding import EBCDIC_ENCODING

    # Build reverse mapping for decoding
    decode_map = {}
    for char, rows in EBCDIC_ENCODING.items():
        key = tuple(rows)
        if key not in decode_map:
            decode_map[key] = char

    def decode_column(col: tuple[bool, ...]) -> str:
        punched = tuple(i for i, p in enumerate(col) if p)
        return decode_map.get(punched, "?")

    # Decode all cards and reassemble
    all_chars = []
    for card in deck.cards:
        for col in card.columns:
            all_chars.append(decode_column(col))

    # Now we need to split into lines based on the original line structure
    # The cards contain padded spaces - we need to use line range info
    lines = []

    for card in deck.cards:
        start_line, end_line = card.source_line_range
        # Each card has 80 columns
        card_text = "".join(decode_column(col) for col in card.columns)
        lines.append(card_text.rstrip())

    return "\n".join(lines)