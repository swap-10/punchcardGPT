"""High-level source file to punch card deck encoding."""

from pathlib import Path

from .card_deck import CardDeck
from .ibm_encoding import IBMCardEncoder


def encode_source_text(text: str, filename: str, tab_width: int = 4) -> CardDeck:
    """Encode source text into a CardDeck.

    Args:
        text: Source code text to encode.
        filename: Name of the source file (for metadata).
        tab_width: Number of spaces per tab (default 4).

    Returns:
        CardDeck containing the encoded source.
    """
    encoder = IBMCardEncoder(tab_width=tab_width)
    encoded_cards = encoder.encode_text(text)

    # Calculate line ranges for each card
    lines = text.splitlines()
    lines_per_card = _calculate_line_ranges(encoded_cards, lines, encoder)

    # Count actual characters (non-padding)
    total_chars = sum(len(line.expandtabs(tab_width)) for line in lines)

    return CardDeck.from_encoded_cards(
        encoded_cards=encoded_cards,
        source_file=filename,
        total_chars=total_chars,
        lines_per_card=lines_per_card,
    )


def encode_source_file(path: Path | str, tab_width: int = 4) -> CardDeck:
    """Encode a source file into a CardDeck.

    Args:
        path: Path to the source file.
        tab_width: Number of spaces per tab (default 4).

    Returns:
        CardDeck containing the encoded source.
    """
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    return encode_source_text(text, path.name, tab_width)


def _calculate_line_ranges(
    encoded_cards: list[list[tuple[bool, ...]]], lines: list[str], encoder: IBMCardEncoder
) -> list[tuple[int, int]]:
    """Calculate which source lines map to each card."""
    if not lines:
        return [(1, 1)] * len(encoded_cards)

    card_line_ranges = []
    current_line = 0

    for card_cols in encoded_cards:
        start_line = current_line + 1
        cols_in_card = 0

        while current_line < len(lines) and cols_in_card < len(card_cols):
            line = lines[current_line]
            expanded = line.expandtabs(encoder.tab_width)
            line_cols = len(expanded)

            if cols_in_card + line_cols <= len(card_cols):
                cols_in_card += line_cols
                current_line += 1
            else:
                # Line doesn't fit, will continue on next card
                break

        end_line = max(current_line, start_line)
        card_line_ranges.append((start_line, end_line))

    return card_line_ranges
