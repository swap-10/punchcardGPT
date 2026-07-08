"""Punch card deck representation."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from typing import Self
else:
    Self = "CardDeck"

from .ibm_encoding import COLS_PER_CARD, ROWS_PER_CARD


@dataclass(frozen=True, slots=True)
class PunchCard:
    """A single 80-column IBM punch card.

    Attributes:
        columns: List of 80 columns, each a tuple of 12 bools (True = hole punched).
        card_number: 1-based index in the deck.
        source_line_range: (start_line, end_line) inclusive, 1-based line numbers from source.
    """

    columns: tuple[tuple[bool, ...], ...]
    card_number: int
    source_line_range: tuple[int, int]

    def __post_init__(self) -> None:
        if len(self.columns) != COLS_PER_CARD:
            raise ValueError(
                f"Card must have exactly {COLS_PER_CARD} columns, got {len(self.columns)}"
            )
        for i, col in enumerate(self.columns):
            if len(col) != ROWS_PER_CARD:
                raise ValueError(f"Column {i} must have {ROWS_PER_CARD} rows, got {len(col)}")

    @property
    def total_punches(self) -> int:
        """Total number of holes punched on this card."""
        return sum(sum(col) for col in self.columns)

    def column_punches(self, col_idx: int) -> int:
        """Number of punches in a specific column (0-79)."""
        return sum(self.columns[col_idx])

    def is_blank(self) -> bool:
        """Check if card has no punches at all."""
        return self.total_punches == 0

    def get_punched_positions(self) -> list[tuple[int, int]]:
        """Return list of (col, row) positions that are punched."""
        positions = []
        for col_idx, col in enumerate(self.columns):
            for row_idx, punched in enumerate(col):
                if punched:
                    positions.append((col_idx, row_idx))
        return positions


@dataclass(frozen=True, slots=True)
class CardDeck:
    """A deck of punch cards representing an encoded source file.

    Attributes:
        cards: Sequence of punch cards in order.
        source_file: Path or name of the original source file.
        total_chars: Total characters encoded (excluding padding).
        encoding: Encoding scheme identifier.
    """

    cards: tuple[PunchCard, ...]
    source_file: str
    total_chars: int
    encoding: str = "IBM-80col-12row"

    def __post_init__(self) -> None:
        if not self.cards:
            raise ValueError("Deck must contain at least one card")

    @property
    def card_count(self) -> int:
        return len(self.cards)

    @property
    def total_punches(self) -> int:
        return sum(card.total_punches for card in self.cards)

    def get_card(self, index: int) -> PunchCard:
        """Get card by 0-based index."""
        return self.cards[index]

    def iter_cards(self):
        """Iterate over cards with 1-based numbering."""
        yield from ((i, card) for i, card in enumerate(self.cards, 1))

    def summary(self) -> str:
        """Return a human-readable summary of the deck."""
        lines = [
            f"Card Deck: {self.source_file}",
            f"  Cards: {self.card_count}",
            f"  Total characters: {self.total_chars}",
            f"  Total punches: {self.total_punches}",
            f"  Encoding: {self.encoding}",
        ]
        for i, card in enumerate(self.cards, 1):
            lines.append(
                f"  Card {i}: lines {card.source_line_range[0]}-{card.source_line_range[1]}, {card.total_punches} punches"
            )
        return "\n".join(lines)

    @classmethod
    def from_encoded_cards(
        cls,
        encoded_cards: list[list[tuple[bool, ...]]],
        source_file: str,
        total_chars: int,
        lines_per_card: list[tuple[int, int]] | None = None,
    ) -> "CardDeck":
        """Create a CardDeck from raw encoded card data."""
        cards = []
        if lines_per_card is None:
            # Estimate line ranges (roughly)
            lines_per_card = [(1, 1)] * len(encoded_cards)

        for i, (card_cols, line_range) in enumerate(zip(encoded_cards, lines_per_card), 1):
            cards.append(
                PunchCard(columns=tuple(card_cols), card_number=i, source_line_range=line_range)
            )

        return cls(cards=tuple(cards), source_file=source_file, total_chars=total_chars)
