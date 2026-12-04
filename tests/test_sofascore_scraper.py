"""
Tests for sofascore_scraper against mocked HTTP responses (requests_mock)
-- no network access, no dependency on SofaScore's live API shape
beyond what's captured in the fixtures.
"""
import json

import pytest

from src import config
from src.services import sofascore_scraper
from tests.conftest import fixture_path


@pytest.fixture
def player_payload():
    with open(fixture_path("sofascore_player.json"), encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def stats_payload():
    with open(fixture_path("sofascore_season_stats.json"), encoding="utf-8") as f:
        return json.load(f)


def test_get_player_info_returns_player_dict(requests_mock, player_payload):
    requests_mock.get(f"{config.SOFASCORE_API_BASE}/player/12345", json=player_payload)
    info = sofascore_scraper.get_player_info(12345)
    assert info["name"] == "Jogador Teste"
    assert info["team"]["name"] == "Clube Teste FC"


def test_get_player_info_missing_player_key_raises(requests_mock):
    requests_mock.get(f"{config.SOFASCORE_API_BASE}/player/999", json={})
    with pytest.raises(sofascore_scraper.SofaScoreError):
        sofascore_scraper.get_player_info(999)


def test_get_player_season_statistics_returns_stats_dict(requests_mock, stats_payload):
    url = f"{config.SOFASCORE_API_BASE}/player/12345/unique-tournament/17/season/52186/statistics/overall"
    requests_mock.get(url, json=stats_payload)
    stats = sofascore_scraper.get_player_season_statistics(12345, 17, 52186)
    assert stats["goals"] == 12
    assert stats["rating"] == 7.4


def test_get_players_season_statistics_combines_rows(requests_mock, player_payload, stats_payload):
    requests_mock.get(f"{config.SOFASCORE_API_BASE}/player/12345", json=player_payload)
    requests_mock.get(
        f"{config.SOFASCORE_API_BASE}/player/12345/unique-tournament/17/season/52186/statistics/overall",
        json=stats_payload,
    )
    df = sofascore_scraper.get_players_season_statistics([12345], 17, 52186)
    assert len(df) == 1
    assert df.iloc[0]["name"] == "Jogador Teste"
    assert df.iloc[0]["goals"] == 12
    assert "_error" not in df.columns


def test_get_players_season_statistics_records_error_without_aborting_batch(requests_mock, player_payload, stats_payload):
    requests_mock.get(f"{config.SOFASCORE_API_BASE}/player/12345", json=player_payload)
    requests_mock.get(
        f"{config.SOFASCORE_API_BASE}/player/12345/unique-tournament/17/season/52186/statistics/overall",
        json=stats_payload,
    )
    requests_mock.get(f"{config.SOFASCORE_API_BASE}/player/99999", status_code=404)

    df = sofascore_scraper.get_players_season_statistics([12345, 99999], 17, 52186)
    assert len(df) == 2
    failed_row = df[df["player_id"] == 99999].iloc[0]
    assert "_error" in failed_row and isinstance(failed_row["_error"], str)
    ok_row = df[df["player_id"] == 12345].iloc[0]
    assert ok_row["name"] == "Jogador Teste"
