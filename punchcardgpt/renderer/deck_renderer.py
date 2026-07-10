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

# Page sizes in mm
A4_WIDTH_MM: Final[float] = 210.0
A4_HEIGHT_MM: Final[float] = 297.0


@dataclass(frozen=True, slots=True)
class LayoutConfig:
    """Configuration for multi-card layout on pages."""

    page_width_mm: float = A4_WIDTH_MM
    page_height_mm: float = A4_HEIGHT_MM
    margin_mm: float = 15.0
    gap_mm: float = 5.0
    cards_per_row: int = 2
    cards_per_col: int = 3
    show_page_numbers: bool = True
    show_cut_marks: bool = True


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

    def render_deck_layout(self, deck: CardDeck, output_path: Path) -> None:
        """Render a multi-page layout SVG with all cards arranged for printing."""

        page_w = self.layout_config.page_width_mm
        page_h = self.layout_config.page_height_mm
        margin = self.layout_config.margin_mm
        gap = self.layout_config.gap_mm
        cpr = self.layout_config.cards_per_row
        cpc = self.layout_config.cards_per_col

        # Import card dimensions from card_renderer
        from .card_renderer import CARD_HEIGHT_MM, CARD_WIDTH_MM

        # Scale cards to fit on page
        avail_w = page_w - 2 * margin - (cpr - 1) * gap
        avail_h = page_h - 2 * margin - (cpc - 1) * gap
        card_w = min(CARD_WIDTH_MM, avail_w / cpr)
        card_h = min(CARD_HEIGHT_MM, avail_h / cpc)
        scale = min(card_w / CARD_WIDTH_MM, card_h / CARD_HEIGHT_MM)

        # Create layout SVG
        svg_parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'width="{page_w}mm" height="{page_h}mm" '
            f'viewBox="0 0 {page_w} {page_h}">',
            f'<rect width="{page_w}" height="{page_h}" fill="white"/>',
        ]

        # Cut marks
        if self.layout_config.show_cut_marks:
            mark_len = 5
            mark_w = 0.5
            for x in [margin, margin + cpr * (card_w + gap) - gap, page_w - margin]:
                svg_parts.append(
                    f'<line x1="{x}" y1="{margin - mark_len}" x2="{x}" y2="{margin}" '
                    f'stroke="black" stroke-width="{mark_w}"/>'
                )
                svg_parts.append(
                    f'<line x1="{x}" y1="{page_h - margin}" x2="{x}" y2="{page_h - margin + mark_len}" '
                    f'stroke="black" stroke-width="{mark_w}"/>'
                )
            for y in [margin, margin + cpc * (card_h + gap) - gap, page_h - margin]:
                svg_parts.append(
                    f'<line x1="{margin - mark_len}" y1="{y}" x2="{margin}" y2="{y}" '
                    f'stroke="black" stroke-width="{mark_w}"/>'
                )
                svg_parts.append(
                    f'<line x1="{page_w - margin}" y1="{y}" x2="{page_w - margin + mark_len}" y2="{y}" '
                    f'stroke="black" stroke-width="{mark_w}"/>'
                )

        # Render each card at its position
        card_renderer = CardRenderer(
            RenderConfig(
                scale=scale,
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

        cards_per_page = cpr * cpc
        num_pages = (len(deck.cards) + cards_per_page - 1) // cards_per_page

        for page_idx in range(num_pages):
            page_offset_x = 0 if num_pages == 1 else page_idx * page_w * 2  # Side by side for now

            for i in range(cards_per_page):
                card_idx = page_idx * cards_per_page + i
                if card_idx >= len(deck.cards):
                    break

                row = i // cpr
                col = i % cpr
                x = margin + col * (card_w + gap) + page_offset_x
                y = margin + row * (card_h + gap)

                card = deck.cards[card_idx]
                card_svg = card_renderer.render(card)

                # Extract inner SVG content and translate
                inner = card_svg[card_svg.find(">") + 1 : card_svg.rfind("</svg>")]
                svg_parts.append(f'<g transform="translate({x},{y}) scale({scale})">{inner}</g>')

            # Page number
            if self.layout_config.show_page_numbers and num_pages > 1:
                svg_parts.append(
                    f'<text x="{page_w / 2 + page_offset_x}" y="{page_h - 5}" '
                    f'font-family="sans-serif" font-size="8" text-anchor="middle" fill="gray">'
                    f"Page {page_idx + 1} of {num_pages}</text>"
                )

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
