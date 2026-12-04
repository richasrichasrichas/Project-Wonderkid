"""
Tests for fbref_scraper's parsing logic against a synthetic fixture
page that mirrors FBref's real structure: a comment-hidden table with
a two-level header and a repeated header row. No network access.
"""
import pandas as pd
import pytest

from src.services import fbref_scraper
from tests.conftest import fixture_path


@pytest.fixture
def page_html():
    with open(fixture_path("fbref_standard_stats.html"), encoding="utf-8") as f:
        return f.read()


def test_extract_table_html_finds_visible_table(page_html):
    html = fbref_scraper.extract_table_html(page_html, "stats_standard_visible")
    assert "Visible Table Player" in html


def test_extract_table_html_finds_comment_hidden_table(page_html):
    html = fbref_scraper.extract_table_html(page_html, "stats_standard")
    assert "Jogador Um" in html


def test_extract_table_html_missing_table_raises(page_html):
    with pytest.raises(fbref_scraper.FBrefError):
        fbref_scraper.extract_table_html(page_html, "does_not_exist")


def test_parse_table_flattens_two_level_header(page_html):
    df = fbref_scraper.parse_table(page_html, "stats_standard")
    assert "Playing Time_MP" in df.columns
    assert "Playing Time_Min" in df.columns
    assert "Performance_Gls" in df.columns


def test_parse_table_drops_repeated_header_row(page_html):
    df = fbref_scraper.parse_table(page_html, "stats_standard")
    # The fixture has 3 real data rows + 1 repeated-header row = 4 raw rows.
    assert len(df) == 3


def test_parse_table_keeps_real_rows_with_footnoted_names(page_html):
    df = fbref_scraper.parse_table(page_html, "stats_standard")
    names = df["Player"].tolist()
    assert "Jogador Um*" in names
    assert "Jogador Dois2" in names


def test_parse_table_numeric_values_readable(page_html):
    df = fbref_scraper.parse_table(page_html, "stats_standard")
    row = df[df["Player"] == "Jogador Um*"].iloc[0]
    assert int(row["Performance_Gls"]) == 18
    assert int(row["Performance_Ast"]) == 7
