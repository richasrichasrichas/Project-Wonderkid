"""
sofascore_scraper.py

Fetches player season statistics from SofaScore's unofficial JSON API.

There's no public/official API docs for this — endpoints below were
reverse-engineered from the requests sofascore.com's own front-end makes
(inspect the Network tab for `/api/v1/...` calls). They can change
without notice; treat this as best-effort.
"""

from __future__ import annotations

import time
from typing import Dict, List, Optional

import pandas as pd
import requests

from .. import config


class SofaScoreError(Exception):
    """Raised when a SofaScore endpoint cannot be fetched/parsed."""


def _get_json(url: str) -> dict:
    """GETs `url` and returns parsed JSON, with retries and a polite delay."""
    last_error: Optional[Exception] = None
    for attempt in range(1, config.MAX_RETRIES + 1):
        try:
            response = requests.get(
                url, headers=config.DEFAULT_HEADERS, timeout=config.REQUEST_TIMEOUT_SECONDS
            )
            response.raise_for_status()
            time.sleep(config.REQUEST_DELAY_SECONDS)
            return response.json()
        except (requests.RequestException, ValueError) as exc:
            last_error = exc
            time.sleep(config.RETRY_BACKOFF_SECONDS * attempt)
    raise SofaScoreError(f"Failed to fetch {url} after {config.MAX_RETRIES} attempts: {last_error}")


def get_player_info(player_id: int) -> dict:
    """Fetches basic player info (name, team, position, ...)."""
    url = f"{config.SOFASCORE_API_BASE}/player/{player_id}"
    data = _get_json(url)
    player = data.get("player")
    if not player:
        raise SofaScoreError(f"No 'player' object in response for player_id={player_id}")
    return player


def get_player_season_statistics(player_id: int, tournament_id: int, season_id: int) -> Dict:
    """
    Fetches one player's aggregated statistics for a given
    tournament/season (e.g. Premier League 2023-24).

    Returns the raw `statistics` dict from SofaScore (flat key/value pairs
    like goals, assists, rating, minutesPlayed, etc. — the exact keys
    depend on the player's position and what SofaScore tracks for that
    competition).
    """
    url = (
        f"{config.SOFASCORE_API_BASE}/player/{player_id}"
        f"/unique-tournament/{tournament_id}/season/{season_id}/statistics/overall"
    )
    data = _get_json(url)
    stats = data.get("statistics")
    if stats is None:
        raise SofaScoreError(
            f"No 'statistics' object for player_id={player_id}, "
            f"tournament_id={tournament_id}, season_id={season_id}"
        )
    return stats


def get_players_season_statistics(
    player_ids: List[int], tournament_id: int, season_id: int
) -> pd.DataFrame:
    """
    Fetches season statistics for a list of player IDs and combines them
    into a single DataFrame, one row per player, prefixed with the
    player's id/name/team for convenience.

    Players that fail to fetch (private profile, no data for that
    tournament/season, transient error after retries, ...) are skipped
    with their error recorded in an `_error` column rather than aborting
    the whole batch.
    """
    rows = []
    for player_id in player_ids:
        row: Dict = {"player_id": player_id}
        try:
            info = get_player_info(player_id)
            row["name"] = info.get("name")
            row["team"] = (info.get("team") or {}).get("name")
            row["position"] = info.get("position")

            stats = get_player_season_statistics(player_id, tournament_id, season_id)
            row.update(stats)
        except SofaScoreError as exc:
            row["_error"] = str(exc)
        rows.append(row)

    return pd.DataFrame(rows)


def main():
    """CLI smoke test — requires network access to sofascore.com."""
    df = get_players_season_statistics(player_ids=[12345], tournament_id=17, season_id=52186)
    print(df.to_string())


if __name__ == "__main__":
    main()
