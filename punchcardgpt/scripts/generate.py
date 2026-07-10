#!/usr/bin/env python3
"""Generate punch card representations from sample source files.

MVP script: encodes all .py files in samples/ directory to outputs/.
"""

from pathlib import Path

from punchcardgpt.encoder import encode_source_file
from punchcardgpt.renderer import RenderConfig, render_binary_grid, render_card, render_deck


def svg_to_png(svg_path: Path, png_path: Path, dpi: int = 300) -> None:
    """Convert SVG file to PNG using cairosvg."""
    import cairosvg

    cairosvg.svg2png(url=str(svg_path), write_to=str(png_path), dpi=dpi)


def main() -> None:
    # Find project root (go up from punchcardgpt/scripts/ to punchcardgpt/ to project root)
    project_root = Path(__file__).parent.parent.parent
    samples_dir = project_root / "punchcardgpt" / "samples"
    outputs_dir = project_root / "outputs"

    sample_files = list(samples_dir.glob("*.py"))
    if not sample_files:
        print(f"No .py files found in {samples_dir}")
        return

    config = RenderConfig(
        scale=1.5, show_grid=True, show_labels=True, show_card_number=True, show_line_range=True
    )

    for sample_path in sample_files:
        print(f"Encoding {sample_path.name}...")
        deck = encode_source_file(sample_path)

        output_dir = outputs_dir / sample_path.stem
        output_dir.mkdir(parents=True, exist_ok=True)

        # Render individual cards as SVG
        svg_dir = output_dir / "svg"
        svg_dir.mkdir(parents=True, exist_ok=True)

        for i, card in enumerate(deck.cards):
            svg_path = svg_dir / f"card_{i:03d}.svg"
            with open(svg_path, "w") as f:
                f.write(render_card(card, config))

        # Render binary grid PNGs (authoritative format for round-trip)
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
