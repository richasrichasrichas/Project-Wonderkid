"""Tests for src/utils/rating.py -- the pipeline <-> rating model bridge."""
import pandas as pd
import pytest

from src.utils.rating import compute_player_ratings


def _raw_df():
    return pd.DataFrame([
        {"player_name": "Young Striker", "position": "FWD", "club": "A FC", "age": 18,
         "g": 15, "xag": 6, "drib": 25, "tkl": 1, "min": 1800},
        {"player_name": "Old Striker", "position": "FWD", "club": "B FC", "age": 32,
         "g": 15, "xag": 6, "drib": 25, "tkl": 1, "min": 1800},
        {"player_name": "Defender", "position": "CB", "club": "C FC", "age": 24,
         "g": 1, "xag": 0, "drib": 3, "tkl": 40, "min": 2600},
    ])


ATTR_MAP = {
    "finishing": "g", "passing_vision": "xag", "dribbling": "drib",
    "tackling": "tkl", "physical": "min", "pace": "min", "positioning": "g",
}


def test_output_has_gui_required_columns():
    out = compute_player_ratings(_raw_df(), ATTR_MAP)
    for col in ["player_name", "position", "club", "age",
                "base_overall", "current_form_overall", "estimated_potential"]:
        assert col in out.columns


def test_row_count_preserved():
    out = compute_player_ratings(_raw_df(), ATTR_MAP)
    assert len(out) == 3


def test_same_base_overall_younger_player_has_higher_potential():
    out = compute_player_ratings(_raw_df(), ATTR_MAP).set_index("player_name")
    young = out.loc["Young Striker"]
    old = out.loc["Old Striker"]
    assert young["base_overall"] == pytest.approx(old["base_overall"])
    assert young["estimated_potential"] > old["estimated_potential"]


def test_current_form_overall_equals_base_overall_without_match_log():
    out = compute_player_ratings(_raw_df(), ATTR_MAP)
    assert (out["base_overall"] == out["current_form_overall"]).all()


def test_unknown_position_raises():
    df = _raw_df()
    df.loc[0, "position"] = "GOALKEEPER_TYPO"
    with pytest.raises(ValueError):
        compute_player_ratings(df, ATTR_MAP)


def test_missing_attribute_for_position_raises():
    incomplete_map = {"finishing": "g"}  # FWD also needs the other 6 attributes
    with pytest.raises(ValueError):
        compute_player_ratings(_raw_df(), incomplete_map)


def test_missing_source_column_raises():
    df = _raw_df().drop(columns=["age"])
    with pytest.raises(ValueError):
        compute_player_ratings(df, ATTR_MAP)
