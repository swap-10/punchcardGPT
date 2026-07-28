"""Deck renderer and layout for punchcardGPT."""

from dataclasses import dataclass
from pathlib import Path
from typing import Final

from ..encoder.card_deck import CardDeck
from .card_renderer import (
    BinaryGridRenderer,
    CardRenderer,
    RenderConfig,
)

# Page sizes in mm (used as bounding box for the grid)
A4_WIDTH_MM: Final[float] = 210.0
A4_HEIGHT_MM: Final[float] = 297.0

# 96 DPI conversion: 1 mm = 96/25.4 pixels
MM_TO_PX: Final[float] = 96.0 / 25.4


@dataclass(frozen=True, slots=True)
class LayoutConfig:
    """Configuration for card grid layout."""

    # Bounding box for the grid (used to constrain max size)
    bounds_width_mm: float = A4_WIDTH_MM
    bounds_height_mm: float = A4_HEIGHT_MM
    margin_mm: float = 15.0
    gap_mm: float = 5.0
    show_cut_marks: bool = True  # Show corner marks for the whole grid

    def optimal_grid(self, num_cards: int) -> tuple[int, int, float]:
        """Calculate optimal (cols, rows, scale) for the given number of cards.

        Returns (cols, rows, scale) where scale is the card scale factor.
        """
        from .card_renderer import CARD_WIDTH_MM, CARD_HEIGHT_MM

        avail_w = self.bounds_width_mm - 2 * self.margin_mm
        avail_h = self.bounds_height_mm - 2 * self.margin_mm

        best_score = float("inf")
        best_cols = 1
        best_rows = 1
        best_scale = 1.0

        # Try reasonable grid sizes
        for cols in range(1, max(2, num_cards) + 1):
            rows = (num_cards + cols - 1) // cols
            if rows > 20:  # reasonable max
                continue

            # Calculate scale needed
            card_w = (avail_w - (cols - 1) * self.gap_mm) / cols
            card_h = (avail_h - (rows - 1) * self.gap_mm) / rows
            scale = min(card_w / CARD_WIDTH_MM, card_h / CARD_HEIGHT_MM)

            if scale <= 0:
                continue

            # Score: prefer scale close to 1 (cards at natural size), prefer ~1:1 grid aspect
            grid_aspect = cols / rows
            grid_aspect_penalty = abs(grid_aspect - 1.0) * 50
            scale_penalty = max(0, 1.0 - scale) * 100
            # Slight penalty for very tall grids (prefer wider)
            tall_penalty = max(0, rows - cols) * 10

            score = scale_penalty + grid_aspect_penalty + tall_penalty

            if score < best_score:
                best_score = score
                best_cols = cols
                best_rows = rows
                best_scale = scale

        return best_cols, best_rows, best_scale


@dataclass(frozen=True, slots=True)
class DeckRenderer:
    """Renders a full deck of cards to SVG and binary grid PNG."""

    card_config: RenderConfig = RenderConfig()
    layout_config: LayoutConfig = LayoutConfig()

    def render_deck_svgs(self, deck: CardDeck, output_dir: Path) -> list[Path]:
        """Render each card in the deck as individual SVG files."""
        output_dir.mkdir(parents=True, exist_ok=True)
        renderer = CardRenderer(self.card_config)
        svg_paths = []

        for i, card in enumerate(deck.cards):
            svg_path = output_dir / f"card_{i:03d}.svg"
            with open(svg_path, "w") as f:
                f.write(renderer.render(card))
            svg_paths.append(svg_path)

        return svg_paths

    def render_deck_binary_grids(self, deck: CardDeck, output_dir: Path) -> list[Path]:
        """Render each card in the deck as binary grid PNG files (for round-trip)."""
        output_dir.mkdir(parents=True, exist_ok=True)
        png_paths = []

        for i, card in enumerate(deck.cards):
            png_path = output_dir / f"card_{i:03d}.png"
            BinaryGridRenderer.render_to_file(card, png_path)
            png_paths.append(png_path)

        return png_paths

    def render_deck_all(self, deck: CardDeck, output_dir: Path) -> dict[str, list[Path]]:
        """Render both SVG and binary grid PNG for all cards."""
        return {
            "svg": self.render_deck_svgs(deck, output_dir / "svg"),
            "binary": self.render_deck_binary_grids(deck, output_dir / "binary"),
        }

    def _mm(self, mm: float) -> float:
        """Convert mm to pixels (96 DPI)."""
        return mm * MM_TO_PX

    def render_deck_layout(self, deck: CardDeck, output_path: Path) -> None:
        """Render a single grid layout SVG with all cards."""

        # Get optimal grid dimensions
        cols, rows, scale = self.layout_config.optimal_grid(len(deck.cards))

        # Convert layout dimensions to pixels
        bounds_w = self._mm(self.layout_config.bounds_width_mm)
        bounds_h = self._mm(self.layout_config.bounds_height_mm)
        margin = self._mm(self.layout_config.margin_mm)
        gap = self._mm(self.layout_config.gap_mm)

        # Import card dimensions
        from .card_renderer import CARD_HEIGHT_MM, CARD_WIDTH_MM

        # Calculate card size at this scale (for positioning)
        native_card_w = self._mm(CARD_WIDTH_MM)
        native_card_h = self._mm(CARD_HEIGHT_MM)
        card_w = native_card_w * scale
        card_h = native_card_h * scale

        # Total grid size
        grid_w = cols * card_w + (cols - 1) * gap
        grid_h = rows * card_h + (rows - 1) * gap

        # Center the grid in the bounds
        offset_x = (bounds_w - grid_w) / 2
        offset_y = (bounds_h - grid_h) / 2

        # Create layout SVG
        svg_parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'width="{bounds_w:.1f}" height="{bounds_h:.1f}" '
            f'viewBox="0 0 {bounds_w:.1f} {bounds_h:.1f}">',
            f'<rect width="{bounds_w:.1f}" height="{bounds_h:.1f}" fill="white"/>',
        ]

        # Grid corner marks
        if self.layout_config.show_cut_marks:
            mark_len = self._mm(5)
            mark_w = self._mm(0.5)
            x0 = offset_x
            y0 = offset_y
            x1 = offset_x + grid_w
            y1 = offset_y + grid_h
            for x in [x0, x1]:
                svg_parts.append(
                    f'<line x1="{x:.1f}" y1="{y0 - mark_len:.1f}" x2="{x:.1f}" y2="{y0:.1f}" '
                    f'stroke="black" stroke-width="{mark_w:.2f}"/>'
                )
                svg_parts.append(
                    f'<line x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y1 + mark_len:.1f}" '
                    f'stroke="black" stroke-width="{mark_w:.2f}"/>'
                )
            for y in [y0, y1]:
                svg_parts.append(
                    f'<line x1="{x0 - mark_len:.1f}" y1="{y:.1f}" x2="{x0:.1f}" y2="{y:.1f}" '
                    f'stroke="black" stroke-width="{mark_w:.2f}"/>'
                )
                svg_parts.append(
                    f'<line x1="{x1:.1f}" y1="{y:.1f}" x2="{x1 + mark_len:.1f}" y2="{y:.1f}" '
                    f'stroke="black" stroke-width="{mark_w:.2f}"/>'
                )

        # Render cards using primitives
        card_renderer = CardRenderer(
            RenderConfig(
                scale=1.0,
                show_grid=self.card_config.show_grid,
                show_labels=self.card_config.show_labels,
                show_card_number=self.card_config.show_card_number,
                show_line_range=self.card_config.show_line_range,
                background_color=self.card_config.background_color,
                hole_color=self.card_config.hole_color,
                grid_color=self.card_config.grid_color,
                label_color=self.card_config.label_color,
            )
        )

        for idx, card in enumerate(deck.cards):
            col = idx % cols
            row = idx // cols
            x = offset_x + col * (card_w + gap)
            y = offset_y + row * (card_h + gap)

            primitives = card_renderer._render_primitives(card)
            svg_parts.append(f'<g transform="translate({x:.1f},{y:.1f}) scale({scale:.4f})">')
            svg_parts.extend(primitives)
            svg_parts.append("</g>")

        svg_parts.append("</svg>")

        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w") as f:
            f.write("\n".join(svg_parts))


def render_deck(deck: CardDeck, output_dir: Path, config: RenderConfig | None = None) -> None:
    """Convenience function to render a full deck (SVG + binary grid PNG)."""
    renderer = DeckRenderer(card_config=config or RenderConfig())
    renderer.render_deck_all(deck, output_dir)
    renderer.render_deck_layout(deck, output_dir / "deck_layout.svg")


def render_deck_layout(
    deck: CardDeck, output_path: Path, config: RenderConfig | None = None
) -> None:
    """Convenience function to render deck layout."""
    renderer = DeckRenderer(card_config=config or RenderConfig())
    renderer.render_deck_layout(deck, output_path)
