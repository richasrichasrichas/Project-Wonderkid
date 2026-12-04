# Project Wonderkid

Scrapes player statistics from FBref and SofaScore, optionally cleans
noisy text fields with a Hugging Face NER model, and exports the result
to CSV via pandas.

## Structure

| File | Purpose |
|---|---|
| `config.py` | Base URLs, headers, timeouts, rate-limit delay |
| `fbref_scraper.py` | Fetches FBref pages and parses tables hidden inside HTML comments |
| `sofascore_scraper.py` | Queries SofaScore's internal JSON API |
| `text_cleaner.py` | `basic_clean` (regex, no deps) + `HFTextCleaner` (HF NER, lazy-loaded) |
| `pipeline.py` | Orchestrates scrape -> clean -> `to_csv(...)` |

`src/utils/player_overall.py` and `src/utils/player_potential.py` hold
the rating model: normalize raw attributes, compute a position-weighted
Base Overall, a recent-form-adjusted Current-Form Overall, and an
age-based Estimated Potential (heuristic or regression). Both are
runnable standalone (`python -m src.utils.player_overall`) for a worked
example.

## GUI

`src/__main__.py` is a KivyMD front-end (desktop/mobile) to browse the
player list produced by the pipeline — search, tap a player, see
Base/Form/Potential overalls and attribute bars. Run it with:

```bash
python -m src
```

It needs a display (SDL2 window backend); it won't run headless.
Without a CSV at `src/data/sample_players.csv` it falls back to a small
built-in sample dataset so the UI is runnable standalone during
development.

## Install

```bash
pip install -r requirements.txt
# transformers + torch are only required if you use HFTextCleaner
```

## Usage

```python
from src.services.pipeline import export_fbref_standard_stats, export_sofascore_player_stats

# FBref: Premier League 2023-2024 standard stats, regex-cleaned names
df = export_fbref_standard_stats(
    comp_id=9, season="2023-2024", comp_slug="Premier-League",
    output_path="fbref_standard_stats.csv",
)

# Same, but route player names through the HF NER cleaner instead
df = export_fbref_standard_stats(
    comp_id=9, season="2023-2024", comp_slug="Premier-League",
    output_path="fbref_standard_stats_hf.csv",
    use_hf_cleaning=True,
)

# SofaScore: season stats for a list of player IDs
df = export_sofascore_player_stats(
    player_ids=[12345, 67890],
    tournament_id=17, season_id=52186,
    output_path="sofascore_player_stats.csv",
)
```

## Important notes

- **FBref actively rate-limits scraping.** `config.REQUEST_DELAY_SECONDS`
  defaults to 3s between requests — don't lower it aggressively, you'll
  get temporarily blocked.
- **The SofaScore endpoints are unofficial** (no public API docs). Get
  `player_id` / `tournament_id` / `season_id` by inspecting the Network
  tab on sofascore.com — these can change without notice.
- **This code was validated offline** against synthetic HTML/JSON
  fixtures that mirror FBref's and SofaScore's real structure (comment-
  hidden tables, two-level headers, repeated header rows, the
  player-info + season-statistics SofaScore calls). It has *not* been
  run against the live sites in this environment, since the sandbox
  network is restricted to a small allowlist of domains (pypi, github,
  etc.) that doesn't include fbref.com or sofascore.com. Test against
  the real URLs in your own environment before relying on it.
- **The KivyMD GUI (`src/__main__.py`) needs a real display** (SDL2
  window backend) — it was syntax/logic-checked but not run end-to-end
  in this headless sandbox (no Xvfb/X server available here).
- Respect each site's Terms of Service and `robots.txt` for your use case.