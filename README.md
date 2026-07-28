# punchcardGPT

This is more of an art project than a software project.
Moved by a certain nostalgia for the first decades of computing where programs and instructions were stored on punch cards, I venture to see what would GPT look like stored on punch cards. About 116 punch cards.

## What

The punch card was the program storage medium of decades ago. Columns of holes on stiff paper encoded instructions for the earliest computers. This project purely for the purpose of fun, tries to bring this full circle. 

A minimal implementation of the modern neural network architecture, expressed through the physical medium that defined the first era of computing.

## Inspirations

- **Andrej Karpathy's [microGPT](https://gist.github.com/karpathy/8627fe009c40f57531cb18360106ce95)** - the cleanest minimal GPT implementation.
- **kuberwastaken**'s [picoGPT](https://github.com/Kuberwastaken/picogpt) - a minified version of microgpt trading off readability for...fun!


## How It Works

1. Takes a source file (a minimal GPT implementation in Python).
2. Encodes each character (or token) into a fixed-width column - an analogue of the 80-column card.
3. Generates a visual representation of the resulting card deck: a grid where each column's holes correspond to the bits of the encoded character.

## Project Layout

```
punchcardGPT/
├── README.md                    # this file
├── LICENSE                      # Apache 2.0 license
├── pyproject.toml               # project configuration & dependencies
├── punchcardgpt/                # main package
│   ├── __init__.py
│   ├── __main__.py              # CLI entry point (python -m punchcardgpt)
│   ├── encoder/                 # source-to-punch-card encoding logic
│   │   ├── __init__.py
│   │   ├── binary_grid.py       # binary grid representation (dots/columns)
│   │   ├── card_deck.py         # CardDeck & Card data structures
│   │   ├── ibm_encoding.py      # IBM 80-column punch card encoding
│   │   ├── python_encoding.py   # Python-specific encoding utilities
│   │   └── source_encoder.py    # source file → CardDeck encoder
│   ├── decoder/                 # punch card → source reconstruction
│   │   ├── __init__.py
│   │   └── binary_grid_parser.py # parse binary grid PNGs back to source
│   ├── renderer/                # visual card generation (SVG, PNG)
│   │   ├── __init__.py
│   │   ├── card_renderer.py     # render individual cards as SVG
│   │   └── deck_renderer.py     # render full deck layout
│   ├── samples/                 # input source files to encode
│   │   ├── __init__.py
│   │   ├── input.txt            # sample training data (names)
│   │   └── microgpt.py          # Karpathy's microGPT implementation
│   ├── scripts/                 # command-line utilities
│   │   ├── generate.py          # encode samples → output cards (MVP)
│   │   ├── read_deck.py         # read binary PNGs → reconstruct & execute source
│   │   ├── reconstructed.py     # reconstructed source output
│   │   └── input.txt            # sample input for scripts
│   └── tests/
│       └── test_encoding.py     # encoding/decoding round-trip tests
└── outputs/                     # generated card images / decks (created at runtime)
    └── <sample_name>/
        ├── svg/                 # individual card SVGs
        ├── binary/              # binary grid PNGs (for decoding)
        └── deck/                # full deck layout SVG + PNG
```

## How to Run

### Prerequisites

- Python ≥ 3.10
- [uv](https://docs.astral.sh/uv/) (recommended) or pip

### Installation

```bash
# Clone and enter the project
cd punchcardGPT

# Install in development mode with uv (recommended)
uv pip install -e .

# Or with pip
pip install -e .

# Install dev dependencies for testing/linting
uv pip install -e ".[dev]"
```

### Generate Punch Cards

Encode a source file into punch card representations:

```bash
# Using the installed CLI entry point (source file required)
python -m punchcardgpt punchcardgpt/samples/microgpt.py

# Or run the script directly with optional output directory
python punchcardgpt/scripts/generate.py punchcardgpt/samples/microgpt.py --output_dir outputs/microgpt
```

This generates (for `microgpt.py`):
- `outputs/microgpt/svg/card_*.svg` — individual card SVGs
- `outputs/microgpt/svg/card_*.png` — PNG renders of each card (300 DPI)
- `outputs/microgpt/binary/card_*.png` — binary grid PNGs (lossless, for decoding)
- `outputs/microgpt/deck/` — full deck layout (SVG + PNG)

### Read & Execute Punch Cards

Reconstruct source from binary grid PNGs and optionally execute it:

```bash
# Reconstruct and print source to stdout
python punchcardgpt/scripts/read_deck.py --deck_dir outputs/microgpt/binary --show-source

# Reconstruct and save to file
python punchcardgpt/scripts/read_deck.py --deck_dir outputs/microgpt/binary --output reconstructed.py

# Reconstruct and execute (passes remaining args to the script)
python punchcardgpt/scripts/read_deck.py --deck_dir outputs/microgpt/binary -- --arg1 --arg2
```

### Run Tests

```bash
# With uv
uv run pytest

# Or with pip-installed pytest
pytest
```

### Linting

```bash
# With uv
uv run ruff check .

# Or with pip-installed ruff
ruff check .
```

## License

Licensed under the Apache License, Version 2.0. See [`LICENSE`](./LICENSE) for the full text.
Referenced works microgpt and picogpt are covered by their respective licenses.