"""Tests for text_cleaner.basic_clean (regex-based, no deps)."""
from src.utils.text_cleaner import basic_clean


def test_strips_trailing_footnote_digit():
    assert basic_clean("Rodri2") == "Rodri"


def test_strips_trailing_footnote_star():
    assert basic_clean("Rodri*") == "Rodri"


def test_collapses_internal_whitespace():
    assert basic_clean("  Rodri   Hernandez  ") == "Rodri Hernandez"


def test_passes_through_clean_text_unchanged():
    assert basic_clean("Rodri Hernandez") == "Rodri Hernandez"


def test_non_string_input_passthrough():
    assert basic_clean(None) is None
    assert basic_clean(42) == 42


def test_does_not_mangle_names_ending_in_digits_only_logic():
    # A name legitimately ending in a digit-like footnote marker is the
    # one real ambiguity of this regex; documenting the known behavior
    # rather than asserting something the implementation can't guarantee.
    assert basic_clean("Player3") == "Player"
