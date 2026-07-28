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

# 96 DPI conversion: 1 mm = 96/25.4 pixels
MM_TO_PX: Final[float] = 96.0 / 25.4


@dataclass(frozen=True, slots=True)
class LayoutConfig:
    """Configuration for multi-card layout on pages."""

    page_width_mm: float = A4_WIDTH_MM
    page_height_mm: float = A4_HEIGHT_MM
    margin_mm: float = 15.0
    gap_mm: float = 5.0
    cards_per_row: int = 2
    cards_per_col: int = 6
    show_page_numbers: bool = True
    show_cut_marks: bool = True

    def with_optimal_layout(self, num_cards: int) -> "LayoutConfig":
        """Return a new LayoutConfig with optimal cards_per_row/col for given card count."""
        from .card_renderer import CARD_WIDTH_MM, CARD_HEIGHT_MM

        # Available space per page
        avail_w = self.page_width_mm - 2 * self.margin_mm
        avail_h = self.page_height_mm - 2 * self.margin_mm

        # Target: use as much page area as possible, preferring ~1:1 page aspect for card layout
        best_score = float("inf")
        best_cpr = 1
        best_cpc = 1

        # Try reasonable grid sizes (1-4 cols, 1-8 rows)
        for cpr in range(1, 5):
            for cpc in range(1, 9):
                cards_per_page = cpr * cpc
                num_pages = (num_cards + cards_per_page - 1) // cards_per_page

                # Calculate scale needed to fit
                card_w = (avail_w - (cpr - 1) * self.gap_mm) / cpr
                card_h = (avail_h - (cpc - 1) * self.gap_mm) / cpc
                scale = min(card_w / CARD_WIDTH_MM, card_h / CARD_HEIGHT_MM)

                # Penalize: small scale (too many cards), many pages (too few cards), extreme aspect
                page_waste = num_pages * cards_per_page - num_cards  # empty slots
                scale_penalty = max(0, 1.0 - scale) * 100  # prefer scale ~1
                page_penalty = max(0, num_pages - 8) * 10   # prefer ≤8 pages
                aspect_penalty = abs(cpr / cpc - 0.33) * 50  # prefer ~1:3 (2:6)

                score = scale_penalty + page_penalty + aspect_penalty + page_waste * 2

                if score < best_score:
                    best_score = score
                    best_cpr = cpr
                    best_cpc = cpc

        return LayoutConfig(
            page_width_mm=self.page_width_mm,
            page_height_mm=self.page_height_mm,
            margin_mm=self.margin_mm,
            gap_mm=self.gap_mm,
            cards_per_row=best_cpr,
            cards_per_col=best_cpc,
            show_page_numbers=self.show_page_numbers,
            show_cut_marks=self.show_cut_marks,
        )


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
        """Render a multi-page layout SVG with all cards arranged for printing."""

        # Use optimal layout for this deck size
        layout = self.layout_config.with_optimal_layout(len(deck.cards))

        # Convert all layout dimensions to pixels
        page_w = self._mm(layout.page_width_mm)
        page_h = self._mm(layout.page_height_mm)
        margin = self._mm(layout.margin_mm)
        gap = self._mm(layout.gap_mm)
        cpr = layout.cards_per_row
        cpc = layout.cards_per_col

        # Import card dimensions from card_renderer (in mm)
        from .card_renderer import CARD_HEIGHT_MM, CARD_WIDTH_MM

        card_w_px = self._mm(CARD_WIDTH_MM)
        card_h_px = self._mm(CARD_HEIGHT_MM)

        # Scale cards to fit on page
        avail_w = page_w - 2 * margin - (cpr - 1) * gap
        avail_h = page_h - 2 * margin - (cpc - 1) * gap
        card_w = min(card_w_px, avail_w / cpr)
        card_h = min(card_h_px, avail_h / cpc)
        scale = min(card_w / card_w_px, card_h / card_h_px)

        cards_per_page = cpr * cpc
        num_pages = (len(deck.cards) + cards_per_page - 1) // cards_per_page

        # Arrange pages in a grid targeting ~2:1 aspect ratio (wider than tall)
        # total_width / total_height ≈ 2
        pages_wide = max(1, int((2 * num_pages * page_h / page_w) ** 0.5))
        if pages_wide > num_pages:
            pages_wide = num_pages
        pages_tall = (num_pages + pages_wide - 1) // pages_wide

        total_width = pages_wide * page_w
        total_height = pages_tall * page_h

        # Create layout SVG - grid of pages (in pixels)
        svg_parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'width="{total_width:.1f}" height="{total_height:.1f}" '
            f'viewBox="0 0 {total_width:.1f} {total_height:.1f}">',
            f'<rect width="{total_width:.1f}" height="{total_height:.1f}" fill="white"/>',
        ]

        # Cut marks (in pixels)
        if layout.show_cut_marks:
            mark_len = self._mm(5)
            mark_w = self._mm(0.5)
            for page_idx in range(num_pages):
                page_col = page_idx % pages_wide
                page_row = page_idx // pages_wide
                page_offset_x = page_col * page_w
                page_offset_y = page_row * page_h
                for x in [margin, margin + cpr * (card_w + gap) - gap, page_w - margin]:
                    x_pos = x + page_offset_x
                    svg_parts.append(
                        f'<line x1="{x_pos:.1f}" y1="{margin - mark_len + page_offset_y:.1f}" '
                        f'x2="{x_pos:.1f}" y2="{margin + page_offset_y:.1f}" '
                        f'stroke="black" stroke-width="{mark_w:.2f}"/>'
                    )
                    svg_parts.append(
                        f'<line x1="{x_pos:.1f}" y1="{page_h - margin + page_offset_y:.1f}" '
                        f'x2="{x_pos:.1f}" y2="{page_h - margin + mark_len + page_offset_y:.1f}" '
                        f'stroke="black" stroke-width="{mark_w:.2f}"/>'
                    )
                for y in [margin, margin + cpc * (card_h + gap) - gap, page_h - margin]:
                    y_pos = y + page_offset_y
                    svg_parts.append(
                        f'<line x1="{margin - mark_len + page_offset_x:.1f}" y1="{y_pos:.1f}" '
                        f'x2="{margin + page_offset_x:.1f}" y2="{y_pos:.1f}" '
                        f'stroke="black" stroke-width="{mark_w:.2f}"/>'
                    )
                    svg_parts.append(
                        f'<line x1="{page_w - margin + page_offset_x:.1f}" y1="{y_pos:.1f}" '
                        f'x2="{page_w - margin + mark_len + page_offset_x:.1f}" y2="{y_pos:.1f}" '
                        f'stroke="black" stroke-width="{mark_w:.2f}"/>'
                    )

        # Render each card at its position
        # Use CardRenderer at scale=1.0 to get primitives at native size, then we transform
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

        # Native card size in pixels (at scale=1.0, 96 DPI)
        native_card_w = self._mm(CARD_WIDTH_MM)
        native_card_h = self._mm(CARD_HEIGHT_MM)

        for page_idx in range(num_pages):
            page_col = page_idx % pages_wide
            page_row = page_idx // pages_wide
            page_offset_x = page_col * page_w
            page_offset_y = page_row * page_h

            for i in range(cards_per_page):
                card_idx = page_idx * cards_per_page + i
                if card_idx >= len(deck.cards):
                    break

                row = i // cpr
                col = i % cpr
                x = margin + col * (card_w + gap) + page_offset_x
                y = margin + row * (card_h + gap) + page_offset_y

                card = deck.cards[card_idx]
                primitives = card_renderer._render_primitives(card)

                # Wrap primitives in a group with transform (translate + scale from native to layout size)
                svg_parts.append(f'<g transform="translate({x:.1f},{y:.1f}) scale({scale:.4f})">')
                svg_parts.extend(primitives)
                svg_parts.append("</g>")

            # Page number
            if layout.show_page_numbers and num_pages > 1:
                svg_parts.append(
                    f'<text x="{page_w / 2 + page_offset_x:.1f}" y="{page_h - self._mm(5) + page_offset_y:.1f}" '
                    f'font-family="sans-serif" font-size="{self._mm(2.5):.1f}" text-anchor="middle" fill="gray">'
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
