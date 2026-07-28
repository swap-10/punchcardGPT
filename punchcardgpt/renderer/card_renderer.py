"""SVG and binary grid renderers for individual IBM punch cards."""

from dataclasses import dataclass
from pathlib import Path
from typing import Final

from PIL import Image

from ..encoder.card_deck import PunchCard

# Physical dimensions (mm)
CARD_WIDTH_MM: Final[float] = 187.325  # 7.375 inches
CARD_HEIGHT_MM: Final[float] = 82.55  # 3.25 inches
HOLE_DIAMETER_MM: Final[float] = 3.0
MARGIN_MM: Final[float] = 5.0
# IBM 5081 standard: 80 columns at 0.087" pitch = 2.2098 mm
COLUMN_PITCH_MM: Final[float] = 0.087 * 25.4
ROW_PITCH_MM: Final[float] = CARD_HEIGHT_MM / 12

# Visual constants
HOLE_RADIUS_MM: Final[float] = HOLE_DIAMETER_MM / 2
STROKE_WIDTH_MM: Final[float] = 0.3
GRID_STROKE_WIDTH_MM: Final[float] = 0.15
FONT_SIZE_MM: Final[float] = 2.0
LABEL_FONT_SIZE_MM: Final[float] = 1.8

# Row names from top to bottom
ROW_NAMES: Final[tuple[str, ...]] = ("12", "11", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9")

# Binary grid image constants
BINARY_CELL_SIZE: Final[int] = 10  # pixels per cell (10x10 grid per hole position)
BINARY_CARD_WIDTH: Final[int] = 80 * BINARY_CELL_SIZE
BINARY_CARD_HEIGHT: Final[int] = 12 * BINARY_CELL_SIZE


@dataclass(frozen=True, slots=True)
class RenderConfig:
    """Configuration for card rendering."""

    scale: float = 1.0  # Scale factor for output size
    show_grid: bool = True  # Show subtle grid lines every 10 columns
    show_labels: bool = True  # Show row/column labels
    show_card_number: bool = True
    show_line_range: bool = True
    background_color: str = "#f5f0e1"  # Card stock color
    hole_color: str = "#1a1a1a"  # Punched hole color
    grid_color: str = "#c0b8a8"  # Grid line color
    label_color: str = "#4a4a4a"  # Label text color


@dataclass(frozen=True, slots=True)
class CardRenderer:
    """Renders a single punch card as SVG."""

    config: RenderConfig = RenderConfig()

    def _mm_to_px(self, mm: float) -> float:
        """Convert mm to SVG user units (pixels at 96 DPI)."""
        return mm * self.config.scale * (96 / 25.4)

    def _render_primitives(self, card: PunchCard) -> list[str]:
        """Render card drawing primitives (without outer SVG wrapper)."""
        margin_px = self._mm_to_px(MARGIN_MM)
        draw_width = self._mm_to_px(CARD_WIDTH_MM) - 2 * margin_px
        draw_height = self._mm_to_px(CARD_HEIGHT_MM) - 2 * margin_px

        col_pitch_px = self._mm_to_px(COLUMN_PITCH_MM)
        row_pitch_px = self._mm_to_px(ROW_PITCH_MM)
        hole_radius_px = self._mm_to_px(HOLE_RADIUS_MM)
        stroke_px = self._mm_to_px(STROKE_WIDTH_MM)

        parts = []

        # Card background
        parts.append(
            f'<rect x="0" y="0" width="{self._mm_to_px(CARD_WIDTH_MM):.1f}" height="{self._mm_to_px(CARD_HEIGHT_MM):.1f}" '
            f'fill="{self.config.background_color}"/>'
        )

        # Card border
        parts.append(
            f'<rect x="{margin_px:.1f}" y="{margin_px:.1f}" '
            f'width="{draw_width:.1f}" height="{draw_height:.1f}" '
            f'fill="none" stroke="{self.config.label_color}" stroke-width="{stroke_px:.2f}"/>'
        )

        # Grid lines (every 10 columns)
        if self.config.show_grid:
            grid_stroke_px = self._mm_to_px(GRID_STROKE_WIDTH_MM)
            for col in range(10, 80, 10):
                x = margin_px + col * col_pitch_px
                parts.append(
                    f'<line x1="{x:.1f}" y1="{margin_px:.1f}" '
                    f'x2="{x:.1f}" y2="{margin_px + draw_height:.1f}" '
                    f'stroke="{self.config.grid_color}" stroke-width="{grid_stroke_px:.2f}" '
                    f'stroke-dasharray="2,2"/>'
                )

        # Row labels (left side)
        if self.config.show_labels:
            label_font_px = self._mm_to_px(LABEL_FONT_SIZE_MM)
            label_x = margin_px - self._mm_to_px(3.0)
            for row_idx, row_name in enumerate(ROW_NAMES):
                y = margin_px + (row_idx + 0.5) * row_pitch_px
                parts.append(
                    f'<text x="{label_x:.1f}" y="{y + label_font_px / 3:.1f}" '
                    f'font-family="monospace" font-size="{label_font_px:.1f}" '
                    f'fill="{self.config.label_color}" text-anchor="end" '
                    f'dominant-baseline="middle">{row_name}</text>'
                )

        # Column numbers (top)
        if self.config.show_labels:
            label_font_px = self._mm_to_px(LABEL_FONT_SIZE_MM)
            label_y = margin_px - self._mm_to_px(2.0)
            for col in range(0, 80, 10):
                x = margin_px + (col + 0.5) * col_pitch_px
                parts.append(
                    f'<text x="{x:.1f}" y="{label_y:.1f}" '
                    f'font-family="monospace" font-size="{label_font_px:.1f}" '
                    f'fill="{self.config.label_color}" text-anchor="middle" '
                    f'dominant-baseline="baseline">{col + 1}</text>'
                )

        # Punch holes
        for col_idx, col in enumerate(card.columns):
            for row_idx, punched in enumerate(col):
                if punched:
                    cx = margin_px + (col_idx + 0.5) * col_pitch_px
                    cy = margin_px + (row_idx + 0.5) * row_pitch_px
                    parts.append(
                        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{hole_radius_px:.1f}" '
                        f'fill="{self.config.hole_color}"/>'
                    )

        # Card number badge (top right)
        if self.config.show_card_number:
            badge_font_px = self._mm_to_px(FONT_SIZE_MM)
            badge_x = self._mm_to_px(CARD_WIDTH_MM) - margin_px - self._mm_to_px(8.0)
            badge_y = margin_px + self._mm_to_px(4.0)
            parts.append(
                f'<text x="{badge_x:.1f}" y="{badge_y:.1f}" '
                f'font-family="monospace" font-size="{badge_font_px:.1f}" '
                f'fill="{self.config.label_color}" font-weight="bold" '
                f'text-anchor="end">Card {card.card_number}</text>'
            )

        # Source line range (bottom left)
        if self.config.show_line_range:
            range_font_px = self._mm_to_px(FONT_SIZE_MM * 0.8)
            range_x = margin_px + self._mm_to_px(3.0)
            range_y = self._mm_to_px(CARD_HEIGHT_MM) - margin_px + self._mm_to_px(3.5)
            start, end = card.source_line_range
            parts.append(
                f'<text x="{range_x:.1f}" y="{range_y:.1f}" '
                f'font-family="monospace" font-size="{range_font_px:.1f}" '
                f'fill="{self.config.label_color}" '
                f'text-anchor="start">Lines {start}-{end}</text>'
            )

        return parts

    def render(self, card: PunchCard) -> str:
        """Render a punch card as SVG string."""
        width_px = self._mm_to_px(CARD_WIDTH_MM)
        height_px = self._mm_to_px(CARD_HEIGHT_MM)

        primitives = self._render_primitives(card)

        svg_parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'width="{width_px:.1f}" height="{height_px:.1f}" '
            f'viewBox="0 0 {width_px:.1f} {height_px:.1f}">',
            *primitives,
            "</svg>",
        ]
        return "\n".join(svg_parts)

    def render_to_file(self, card: PunchCard, path: str) -> None:
        """Render card and write to file."""
        svg = self.render(card)
        with open(path, "w") as f:
            f.write(svg)


class BinaryGridRenderer:
    """Renders a punch card as a pure binary pixel grid PNG.

    Each card is rendered as 800x120 pixels (80 cols x 12 rows, each cell 10x10 pixels).
    White (255) = no hole, Black (0) = hole punched.
    """

    CELL_SIZE: Final[int] = BINARY_CELL_SIZE
    IMG_WIDTH: Final[int] = BINARY_CARD_WIDTH
    IMG_HEIGHT: Final[int] = BINARY_CARD_HEIGHT

    @staticmethod
    def render(card: PunchCard) -> Image:
        """Render a punch card as a binary grid PIL Image."""

        img = Image.new("L", (BinaryGridRenderer.IMG_WIDTH, BinaryGridRenderer.IMG_HEIGHT), 255)
        pixels = img.load()

        for col_idx, col in enumerate(card.columns):
            for row_idx, punched in enumerate(col):
                if punched:
                    # Fill the 10x10 cell with black
                    x0 = col_idx * BinaryGridRenderer.CELL_SIZE
                    y0 = row_idx * BinaryGridRenderer.CELL_SIZE
                    for dy in range(BinaryGridRenderer.CELL_SIZE):
                        for dx in range(BinaryGridRenderer.CELL_SIZE):
                            pixels[x0 + dx, y0 + dy] = 0

        return img

    @staticmethod
    def render_to_file(card: PunchCard, path: Path) -> None:
        """Render card and save as binary grid PNG."""
        img = BinaryGridRenderer.render(card)
        img.save(path)


def render_card(card: PunchCard, config: RenderConfig | None = None) -> str:
    """Convenience function to render a single card as SVG."""
    renderer = CardRenderer(config or RenderConfig())
    return renderer.render(card)


def render_binary_grid(card: PunchCard, path: Path) -> None:
    """Convenience function to render a single card as binary grid PNG."""
    BinaryGridRenderer.render_to_file(card, path)
