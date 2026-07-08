"""Encoder package for punchcardGPT.

Converts source code into IBM 80-column punch card representations.
"""

from .card_deck import CardDeck, PunchCard
from .ibm_encoding import (
    COLS_PER_CARD,
    ROW_NAMES,
    ROWS_PER_CARD,
    IBMCardEncoder,
    decode_column,
    encode_char,
    encode_line,
    encode_text,
)
from .source_encoder import encode_source_file, encode_source_text

__all__ = [
    # ibm_encoding
    "IBMCardEncoder",
    "COLS_PER_CARD",
    "ROWS_PER_CARD",
    "ROW_NAMES",
    "encode_char",
    "encode_line",
    "encode_text",
    "decode_column",
    # card_deck
    "PunchCard",
    "CardDeck",
    # source_encoder
    "encode_source_text",
    "encode_source_file",
]
