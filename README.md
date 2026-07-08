# punchcardGPT

**Encoding minimal GPT implementations as physical punch cards.** A tribute to the lineage that runs from Hollerith's tabulating machines, through the first stored-program computers, to Karpathy's nanoGPT and the people who made it even smaller.

## What

This project takes a minimal GPT implementation — one of those tiny, readable reimplementations of the transformer architecture (nanoGPT, microgpt, the 200-line, 100-line, 60-line variants) — and translates its source code into a **punch card** representation.

The punch card was the original program storage medium. Columns of holes on stiff paper encoded instructions for the earliest computers. This project completes a kind of historical loop: a minimal implementation of the modern neural network architecture, expressed through the physical medium that defined the first era of computing.

## Inspirations

- **Andrej Karpathy's [microGPT](https://gist.github.com/karpathy/8627fe009c40f57531cb18360106ce95)** — the cleanest minimal GPT implementation.
- **Microgpt & friends** — the community's drive to push "minimum viable transformer" ever smaller: 200 lines, 100 lines, 60 lines.
- **QR-code and image-encoded source** — people already render these tiny implementations as visual artifacts (QR codes, images). A punch card is another natural encoding: structured, columnar, physical, readable by a machine.

## How It Works (planned)

1. Takes a source file (a minimal GPT implementation in Python).
2. Encodes each character (or token) into a fixed-width column — a modern analogue of the 80-column card.
3. Generates a visual representation of the resulting card deck: a grid where each column's holes correspond to the bits of the encoded character.
4. Optionally produces a printable layout ready for a perforator — or at least a high-quality image that looks like one.

## Project Layout

```
punchcardGPT/
├── README.md            # this file
├── encoder/             # source-to-punch-card encoding logic
├── renderer/            # visual card generation (SVG, PNG, printable PDF)
├── samples/             # input source files to encode
└── outputs/             # generated card images / decks
```

_Structure will firm up as the first implementation lands._

## License

Licensed under the Apache License, Version 2.0. See [`LICENSE`](./LICENSE) for the full text.