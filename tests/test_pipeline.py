"""Tests for pipeline.merge_fbref_sofascore (name-normalized join)."""
import pandas as pd

from src.services.pipeline import merge_fbref_sofascore


def test_merges_on_normalized_names_ignoring_accents_and_case():
    fbref_df = pd.DataFrame([{"Player": "Rodri Hernández", "Performance_Gls": 5}])
    sofascore_df = pd.DataFrame([{"name": "RODRI HERNANDEZ", "rating": 7.8}])

    merged = merge_fbref_sofascore(fbref_df, sofascore_df)

    assert len(merged) == 1
    assert merged.iloc[0]["Performance_Gls"] == 5
    assert merged.iloc[0]["rating"] == 7.8


def test_non_matching_names_produce_empty_result():
    fbref_df = pd.DataFrame([{"Player": "Someone Else", "Performance_Gls": 5}])
    sofascore_df = pd.DataFrame([{"name": "Totally Different Player", "rating": 7.8}])

    merged = merge_fbref_sofascore(fbref_df, sofascore_df)
    assert len(merged) == 0


def test_writes_output_csv_when_path_given(tmp_path):
    fbref_df = pd.DataFrame([{"Player": "A", "Performance_Gls": 1}])
    sofascore_df = pd.DataFrame([{"name": "A", "rating": 7.0}])
    out_path = tmp_path / "merged.csv"

    merge_fbref_sofascore(fbref_df, sofascore_df, output_path=str(out_path))

    assert out_path.exists()
    assert "rating" in out_path.read_text()
