"""Binary grid PNG parser for punchcardGPT.

Reads binary grid PNG files and reconstructs CardDeck from them.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Final

from PIL import Image

from ..encoder.card_deck import CardDeck, PunchCard
from ..encoder.ibm_encoding import decode_columns

# Binary grid image constants (must match renderer)
CELL_SIZE: Final[int] = 10  # pixels per cell (10x10 grid per hole position)
CARD_WIDTH: Final[int] = 80 * CELL_SIZE
CARD_HEIGHT: Final[int] = 12 * CELL_SIZE

# Threshold for determining punched vs unpunched (0-255, 128 is midpoint)
THRESHOLD: Final[int] = 128


@dataclass(frozen=True, slots=True)
class BinaryGridParserConfig:
    """Configuration for binary grid parsing."""

    cell_size: int = CELL_SIZE
    card_width: int = CARD_WIDTH
    card_height: int = CARD_HEIGHT
    threshold: int = THRESHOLD
    expected_card_count: int | None = None  # If None, infers from filenames


class BinaryGridParser:
    """Parses binary grid PNG files and reconstructs CardDeck."""

    config: BinaryGridParserConfig

    def __init__(self, config: BinaryGridParserConfig | None = None):
        self.config = config or BinaryGridParserConfig()

    def parse_card(self, path: Path) -> PunchCard:
        """Parse a single binary grid PNG into a PunchCard."""
        img = Image.open(path).convert("L")  # Convert to grayscale
        width, height = img.size

        if width != self.config.card_width or height != self.config.card_height:
            raise ValueError(
                f"Image {path} has unexpected dimensions {width}x{height}, "
                f"expected {self.config.card_width}x{self.config.card_height}"
            )

        pixels = img.load()
        card_num = self._extract_card_number(path)

        # Extract columns (80 cols x 12 rows)
        columns: list[tuple[bool, ...]] = []
        for col_idx in range(80):
            col_bits = []
            for row_idx in range(12):
                # Sample the center of each cell
                px = col_idx * self.config.cell_size + self.config.cell_size // 2
                py = row_idx * self.config.cell_size + self.config.cell_size // 2
                val = pixels[px, py]
                col_bits.append(val < self.config.threshold)  # True = punched (dark)
            columns.append(tuple(col_bits))

        return PunchCard(
            columns=tuple(columns),
            card_number=card_num,
            source_line_range=(0, 0),  # Will be reconstructed later
        )

    def parse_deck(self, directory: Path) -> CardDeck:
        """Parse all binary grid PNG files in a directory into a CardDeck."""
        png_files = sorted(directory.glob("card_*.png"))

        if not png_files:
            raise ValueError(f"No card_*.png files found in {directory}")

        if self.config.expected_card_count is not None:
            if len(png_files) != self.config.expected_card_count:
                raise ValueError(
                    f"Expected {self.config.expected_card_count} cards, "
                    f"found {len(png_files)} in {directory}"
                )

        cards = [self.parse_card(png) for png in png_files]

        # Reconstruct metadata
        source_filename = directory.name
        # Estimate total characters: sum of non-space chars per card
        total_chars = sum(
            sum(1 for col in card.columns for punched in col if punched) for card in cards
        )
        return CardDeck(cards=tuple(cards), source_file=source_filename, total_chars=total_chars)

    @staticmethod
    def _extract_card_number(path: Path) -> int:
        """Extract card number from filename like card_001.png."""
        stem = path.stem  # e.g., "card_001"
        try:
            return int(stem.split("_")[1])
        except (IndexError, ValueError):
            raise ValueError(f"Cannot extract card number from filename: {path.name}")


def decode_card_to_text(card: PunchCard) -> str:
    """Decode a single PunchCard back to text (one line per card)."""
    return decode_columns(card.columns)


def decode_deck_to_source(deck: CardDeck) -> str:
    """Decode a full CardDeck back to source text."""
    # Each card now contains embedded newline markers, so just concatenate
    text = "".join(decode_card_to_text(card) for card in deck.cards)
    # Strip trailing padding but preserve internal newlines
    return text.rstrip(" \x00")


def decode_binary_grid(pixels: list[list[int]], threshold: int = THRESHOLD) -> str:
    """Decode a binary grid (list of lists of 0/1) directly to text.

    Args:
        pixels: 2D list [row][col] where 1=punched, 0=blank
        threshold: If pixels are 0-255, treat < threshold as punched

    Returns:
        Decoded text string (80 chars max)
    """
    if not pixels or not pixels[0]:
        return ""

    # Convert to column format expected by decoder
    num_rows = len(pixels)
    num_cols = len(pixels[0])

    columns = []
    for col_idx in range(min(num_cols, 80)):
        col_bits = []
        for row_idx in range(min(num_rows, 12)):
            val = pixels[row_idx][col_idx]
            col_bits.append(val < threshold if isinstance(val, int) else bool(val))
        columns.append(tuple(col_bits))

    return decode_columns(tuple(columns))


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python -m punchcardgpt.decoder.binary_grid_parser <directory>")
        sys.exit(1)

    parser = BinaryGridParser()
    deck = parser.parse_deck(Path(sys.argv[1]))
    source = decode_deck_to_source(deck)
    print(source)