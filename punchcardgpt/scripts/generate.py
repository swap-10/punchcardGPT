#!/usr/bin/env python3
"""Generate punch card representations from a source file.

Usage: python -m punchcardgpt <source_file> [--output_dir <dir>]
"""
import argparse
from pathlib import Path

from punchcardgpt.encoder import encode_source_file
from punchcardgpt.renderer import RenderConfig, render_binary_grid, render_card, render_deck


def svg_to_png(svg_path: Path, png_path: Path, dpi: int = 300) -> None:
    """Convert SVG file to PNG using cairosvg."""
    import cairosvg

    cairosvg.svg2png(url=str(svg_path), write_to=str(png_path), dpi=dpi)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Encode a source file into punch card representations"
    )
    parser.add_argument(
        "--source_file",
        type=Path,
        help="Path to the source file to encode",
    )
    parser.add_argument(
        "--output_dir",
        type=Path,
        default=None,
        help="Output directory (default: outputs/<source_stem>)",
    )
    args = parser.parse_args()

    source_path = args.source_file
    if not source_path.exists():
        print(f"Error: Source file not found: {source_path}")
        return

    project_root = Path(__file__).parent.parent.parent
    outputs_dir = project_root / "outputs"

    print(f"Encoding {source_path.name}...")
    deck = encode_source_file(source_path)

    output_dir = args.output_dir or (outputs_dir / source_path.stem)
    output_dir.mkdir(parents=True, exist_ok=True)

    config = RenderConfig(
        scale=1.5, show_grid=True, show_labels=True, show_card_number=True, show_line_range=True
    )

    # Render individual cards as SVG
    svg_dir = output_dir / "svg"
    svg_dir.mkdir(parents=True, exist_ok=True)

    for i, card in enumerate(deck.cards):
        svg_path = svg_dir / f"card_{i:03d}.svg"
        with open(svg_path, "w") as f:
            f.write(render_card(card, config))

    # Render binary grid PNGs (more versatile to handle and convert back to source)
    binary_dir = output_dir / "binary"
    binary_dir.mkdir(parents=True, exist_ok=True)

    for i, card in enumerate(deck.cards):
        png_path = binary_dir / f"card_{i:03d}.png"
        render_binary_grid(card, png_path)

    # Render deck layout
    render_deck(deck, output_dir, config)

    # Convert SVG to PNG for visual reference
    for svg_path in svg_dir.glob("*.svg"):
        png_path = svg_path.with_suffix(".png")
        try:
            svg_to_png(svg_path, png_path, dpi=300)
            print(f"  Generated {svg_path.relative_to(output_dir)} + {png_path.relative_to(output_dir)}")
        except Exception as e:
            print(f"  Failed to convert {svg_path.name} to PNG: {e}")

    print(f"  Binary grid: {len(deck.cards)} card PNGs in {binary_dir.relative_to(outputs_dir)}")

    # Print deck summary
    print(
        f"  Deck: {deck.card_count} cards, {deck.total_chars} chars, {deck.total_punches} punches"
    )
    print(f"  Output: {output_dir.relative_to(outputs_dir)}")


if __name__ == "__main__":
    main()
