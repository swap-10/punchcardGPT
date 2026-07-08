#!/usr/bin/env python3
"""Entry point for punchcardGPT CLI."""

import sys
from pathlib import Path

from punchcardgpt.scripts.generate import main

# Ensure punchcardgpt is importable when run as script
sys.path.insert(0, str(Path(__file__).parent.parent))


if __name__ == "__main__":
    main()
