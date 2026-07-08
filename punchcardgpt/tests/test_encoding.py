"""Tests for punchcardGPT encoder."""

import pytest

from punchcardgpt.encoder import IBMCardEncoder, encode_source_text


def test_encode_char():
    """Test single character encoding."""
    encoder = IBMCardEncoder()

    # Test letters
    a_col = encoder.encode_char("A")
    assert len(a_col) == 12
    assert sum(a_col) == 2  # A = 12 + 1

    # Test digits
    zero_col = encoder.encode_char("0")
    assert sum(zero_col) == 1  # 0 = row 0 only

    # Test space (blank)
    space_col = encoder.encode_char(" ")
    assert sum(space_col) == 0

    # Test unknown char defaults to space
    unknown_col = encoder.encode_char("🦄")
    assert sum(unknown_col) == 0


def test_encode_line():
    """Test line encoding."""
    encoder = IBMCardEncoder()
    line = "hello"
    cols = encoder.encode_line(line)

    assert len(cols) == 80
    # First 5 columns should have punches for "hello"
    assert sum(cols[0]) > 0  # h
    assert sum(cols[1]) > 0  # e
    assert sum(cols[2]) > 0  # l
    assert sum(cols[3]) > 0  # l
    assert sum(cols[4]) > 0  # o
    # Rest should be blank
    for i in range(5, 80):
        assert sum(cols[i]) == 0


def test_encode_text_simple():
    """Test multi-line text encoding."""
    encoder = IBMCardEncoder()
    text = "line1\nline2"
    cards = encoder.encode_text(text)

    assert len(cards) == 2  # Two lines fit on one card each
    assert len(cards[0]) == 80
    assert len(cards[1]) == 80


def test_encode_source_text():
    """Test high-level source encoding."""
    text = "def hello():\n    print('world')"
    deck = encode_source_text(text, "test.py")

    assert deck.source_file == "test.py"
    assert deck.card_count >= 1
    assert deck.total_chars > 0
    assert deck.encoding == "IBM-80col-12row"

    # Check first card
    card = deck.get_card(0)
    assert card.card_number == 1
    assert len(card.columns) == 80
    for col in card.columns:
        assert len(col) == 12


def test_card_deck_summary():
    """Test deck summary generation."""
    text = "test"
    deck = encode_source_text(text, "test.py")
    summary = deck.summary()

    assert "Card Deck: test.py" in summary
    assert "Cards:" in summary
    assert "Total characters:" in summary
    assert "Total punches:" in summary


def test_decode_column():
    """Test column decoding."""
    from punchcardgpt.encoder import decode_column

    # A = rows 12 (0) and 1 (3) punched
    a_col = (True, False, False, True, False, False, False, False, False, False, False, False)
    assert decode_column(a_col) == "A"

    # Blank column
    blank_col = (False,) * 12
    assert decode_column(blank_col) == " "


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
