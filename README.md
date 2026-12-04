<div align="center">

# ⚽ Project Wonderkid

**Scrape player stats from FBref & SofaScore, rate them, scout the next wonderkid.**

![Python](https://img.shields.io/badge/python-3.10%2B-blue?logo=python&logoColor=white)
![Pandas](https://img.shields.io/badge/pandas-data-150458?logo=pandas&logoColor=white)
![KivyMD](https://img.shields.io/badge/UI-KivyMD-7f52ff?logo=kivy&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)
![Status](https://img.shields.io/badge/status-MVP-orange)
![CI](https://github.com/richasrichasrichas/Project-Wonderkid/actions/workflows/ci.yml/badge.svg)

</div>

---

Scrapes player statistics from **FBref** and **SofaScore**, optionally
cleans noisy text fields with a Hugging Face NER model, computes a
**position-weighted overall rating + growth potential**, and exports
everything to CSV via pandas — with a KivyMD app to browse the result.

## 📋 Table of contents

- [Structure](#-structure)
- [Rating model](#-rating-model)
- [GUI](#-gui)
- [Install](#-install)
- [Usage](#-usage)
- [Testing](#-testing)
- [Docker](#-docker)
- [Important notes](#-important-notes)

## 🗂 Structure

| File | Purpose |
|---|---|
| `src/config.py` | Base URLs, headers, timeouts, rate-limit delay |
| `src/services/fbref_scraper.py` | Fetches FBref pages and parses tables hidden inside HTML comments |
| `src/services/sofascore_scraper.py` | Queries SofaScore's internal JSON API |
| `src/utils/text_cleaner.py` | `basic_clean` (regex, no deps) + `HFTextCleaner` (HF NER, lazy-loaded) |
| `src/services/pipeline.py` | Orchestrates scrape → clean → rate → `to_csv(...)` |
| `src/utils/player_overall.py` | Position-weighted Base/Current-Form Overall rating |
| `src/utils/player_potential.py` | Age-based growth Potential (heuristic or regression) |
| `src/utils/rating.py` | Bridges raw scraped stats to the rating model and to the GUI's required CSV columns |
| `src/cli.py` | Headless CLI entry point (what the Docker image runs) |
| `src/__main__.py` | KivyMD front-end to browse the scouted players |
| `src/data/sample_players.csv` | Fixture dataset the GUI loads when no real pipeline CSV exists yet |
| `tests/` | pytest suite — no network required, see [Testing](#-testing) |

## 📈 Rating model

`src/utils/player_overall.py` and `src/utils/player_potential.py` hold
the rating model:

- normalizes raw attributes per position (`POSITION_WEIGHTS`)
- computes a **Base Overall** and a recent-form-adjusted **Current-Form
  Overall**
- estimates an age-based **Potential** two ways — a fast heuristic that
  needs no history, or a regression fitted on population growth-rate data

Both are runnable standalone for a worked example:

```bash
python -m src.utils.player_overall
python -m src.utils.player_potential
```

## 🖥 GUI

`src/__main__.py` is a KivyMD front-end (desktop/mobile) to browse the
player list produced by the pipeline — search, tap a player, see
Base/Form/Potential overalls and attribute bars.

```bash
python -m src
```

> Needs a display (SDL2 window backend); it won't run headless.
> `src/data/sample_players.csv` is committed with fixture data matching
> this exact format, so the UI has something real to load out of the
> box; it falls back to a small built-in sample dataset only if that
> file is ever missing/deleted.

## 📦 Install

```bash
pip install -r requirements.txt
pip install -r requirements-nlp.txt   # only if you use HFTextCleaner / --hf-clean
pip install -r requirements-gui.txt   # only to run the GUI (python -m src)
pip install -r requirements-dev.txt   # only for running tests/lint
```

Or as an installable package (equivalent extras, via `pyproject.toml`):

```bash
pip install -e .            # core only
pip install -e ".[nlp]"     # + HFTextCleaner deps
pip install -e ".[gui]"     # + KivyMD
pip install -e ".[dev]"     # + pytest/ruff
```

## 🚀 Usage

```python
from src.services.pipeline import (
    export_fbref_standard_stats,
    export_sofascore_player_stats,
    export_full_scouting_report,
)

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

# End-to-end: scrape -> clean -> rate (player_overall/player_potential)
# -> CSV in the exact shape the GUI (src/__main__.py) expects.
# attribute_map tells the rating model which raw scraped column drives
# each model attribute -- inspect your scraped columns and adjust.
df = export_full_scouting_report(
    comp_id=9, season="2023-2024", comp_slug="Premier-League",
    attribute_map={
        "finishing": "Performance_Gls", "passing_vision": "Expected_xAG",
        "dribbling": "Performance_Gls", "tackling": "Performance_Gls",
        "physical": "Playing Time_Min", "pace": "Playing Time_Min",
        "positioning": "Performance_Gls",
    },
    output_path="scouting_report.csv",
)
```

Or headless via the CLI (same thing `docker run` invokes):

```bash
python -m src.cli fbref --comp-id 9 --season 2023-2024 \
    --comp-slug Premier-League --output fbref_standard_stats.csv

python -m src.cli sofascore --player-ids 12345,67890 \
    --tournament-id 17 --season-id 52186 --output sofascore_player_stats.csv
```

## 🧪 Testing

```bash
pip install -r requirements-dev.txt
pytest -q          # 48 tests, no network access required
ruff check src tests
```

The suite covers the rating model (normalization, base/current-form
overall, heuristic + regression potential), the `rating.py` bridge
between raw stats and the GUI's required columns, `basic_clean`,
`merge_fbref_sofascore`'s normalized-name join, and the scraper
parsing logic — FBref against a synthetic fixture page
(`tests/fixtures/fbref_standard_stats.html`) that reproduces its
comment-hidden table / two-level header / repeated header rows, and
SofaScore against mocked HTTP responses (`requests_mock`) including
the partial-batch-failure path. CI (`.github/workflows/ci.yml`) runs
this on every push/PR across Python 3.10-3.12.

## 🐳 Docker

The image runs `src/cli.py` (headless — core deps only, ~small image).
The KivyMD GUI needs a real display, so it's deliberately **not**
installed in the container.

```bash
docker compose build
docker compose run --rm wonderkid fbref \
    --comp-id 9 --season 2023-2024 --comp-slug Premier-League \
    --output /app/output/fbref.csv
```

Output lands in `./output` on the host (mounted as `/app/output` in the
container). Plain `docker` works the same way:

```bash
docker build -t project-wonderkid .
docker run --rm -v "$(pwd)/output:/app/output" project-wonderkid \
    sofascore --player-ids 12345,67890 --tournament-id 17 --season-id 52186 \
    --output /app/output/sofascore.csv
```

## 🔁 CI/CD

`.github/workflows/ci.yml` runs on every push/PR to `main`:

1. **test** — lint (`ruff`) + the full pytest suite, on Python
   3.10/3.11/3.12.
2. **docker** — on push to `main` (not PRs), once `test` is green:
   builds the image and pushes it to GitHub Container Registry as
   `ghcr.io/richasrichasrichas/project-wonderkid`, tagged `latest`,
   `main`, and `sha-<short-sha>`.
3. **release** — on a `v*.*.*` tag, once `test` is green: builds the
   sdist/wheel (`python -m build`) and attaches them to an
   auto-generated GitHub Release.

Pull the latest built image directly instead of building locally:

```bash
docker pull ghcr.io/richasrichasrichas/project-wonderkid:latest
docker run --rm -v "$(pwd)/output:/app/output" \
    ghcr.io/richasrichasrichas/project-wonderkid:latest \
    fbref --comp-id 9 --season 2023-2024 --comp-slug Premier-League \
    --output /app/output/fbref.csv
```

To cut a release: `git tag v0.1.0 && git push origin v0.1.0`.

## ⚠️ Important notes

- **FBref actively rate-limits scraping.** `config.REQUEST_DELAY_SECONDS`
  defaults to 3s between requests — don't lower it aggressively, you'll
  get temporarily blocked.
- **The SofaScore endpoints are unofficial** (no public API docs). Get
  `player_id` / `tournament_id` / `season_id` by inspecting the Network
  tab on sofascore.com — these can change without notice.
- **Both sites actively block scripted requests** — a plain `requests.get`
  against fbref.com or api.sofascore.com commonly comes back `403
  Forbidden` even with a normal browser User-Agent, confirmed by running
  the real CLI/Docker image against the live sites. You'll likely need
  your own IP/session, residential proxy, or browser automation to get
  through in practice; the parsing logic itself (comment-hidden tables,
  two-level headers, repeated header rows, the player-info +
  season-statistics SofaScore calls) is now covered by real automated
  tests against synthetic fixtures (`tests/`, see
  [Testing](#-testing)) that mirror each site's real structure — but
  bypassing the 403 itself is explicitly out of scope here.
- **`export_full_scouting_report`'s `attribute_map` is a judgement call,
  not a fixed mapping.** Nothing about FBref's raw columns inherently
  means "finishing" or "passing vision" — you decide which scraped stat
  drives which model attribute, and that choice should change per
  competition/table. There's no universally "correct" default.
- **The KivyMD GUI (`src/__main__.py`) needs a real display** (SDL2
  window backend) — it was syntax/logic-checked but not run end-to-end
  in this headless sandbox (no Xvfb/X server available here).
- Respect each site's Terms of Service and `robots.txt` for your use case.

---

<div align="center">
<sub>Built for personal scouting/data projects — not affiliated with FBref or SofaScore.</sub>
</div>
