#!/usr/bin/env python3
"""Read punch card deck from binary grid PNGs, reconstruct source, and execute it.

This is the round-trip script: PNG directory -> CardDeck -> source text -> Python execution.
"""

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

# Ensure punchcardgpt is importable
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from punchcardgpt.decoder import BinaryGridParser, decode_deck_to_source


def read_and_reconstruct(deck_dir: Path) -> str:
    """Read binary grid PNGs from directory and reconstruct source text."""
    parser = BinaryGridParser()
    deck = parser.parse_deck(deck_dir)
    source = decode_deck_to_source(deck)
    return source


def execute_source(source: str, args: list[str] | None = None) -> int:
    """Execute the reconstructed source text as a Python script."""
    if not source.strip():
        print("Error: Reconstructed source is empty!", file=sys.stderr)
        return 1

    # Write source to a temporary file
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
        f.write(source)
        temp_path = Path(f.name)

    try:
        # Execute with python, passing any additional arguments
        cmd = [sys.executable, str(temp_path)]
        if args:
            cmd.extend(args)
        result = subprocess.run(cmd)
        return result.returncode
    finally:
        # Clean up temp file
        try:
            temp_path.unlink()
        except OSError:
            pass


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Read binary grid punch card PNGs and execute reconstructed source"
    )
    parser.add_argument(
        "--deck_dir",
        type=Path,
        help="Directory containing card_*.png binary grid PNG files",
    )
    parser.add_argument(
        "--show-source",
        action="store_true",
        help="Print reconstructed source to stdout without executing",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Write reconstructed source to this file instead of executing",
    )
    parser.add_argument(
        "script_args",
        nargs=argparse.REMAINDER,
        help="Arguments to pass to the reconstructed script",
    )

    args = parser.parse_args()

    deck_dir = args.deck_dir
    if not deck_dir.exists():
        print(f"Error: Directory not found: {deck_dir}", file=sys.stderr)
        return 1

    if not deck_dir.is_dir():
        print(f"Error: Not a directory: {deck_dir}", file=sys.stderr)
        return 1

    try:
        source = read_and_reconstruct(deck_dir)
    except Exception as e:
        print(f"Error reading deck: {e}", file=sys.stderr)
        return 1
    
    print(f"Args: {str(args)}")
    if args.show_source:
        print(source)
        return 0

    if args.output:
        args.output.write_text(source)
        print(f"Source written to {args.output}")
        return 0

    # Execute the source
    return execute_source(source, args.script_args or [])


if __name__ == "__main__":
    sys.exit(main())