"""
cli.py

Headless command-line entry point for the scraping pipeline — this is
what the Docker image runs, since the KivyMD GUI (`src/__main__.py`)
needs a real display and isn't meant to run in a container.

Examples:
    python -m src.cli fbref --comp-id 9 --season 2023-2024 \\
        --comp-slug Premier-League --output /app/output/fbref.csv

    python -m src.cli sofascore --player-ids 12345,67890 \\
        --tournament-id 17 --season-id 52186 \\
        --output /app/output/sofascore.csv
"""
from __future__ import annotations

import argparse
import logging
import sys

from .services import pipeline

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m src.cli",
        description="Scrape player stats from FBref/SofaScore and export to CSV.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    fbref = subparsers.add_parser("fbref", help="Scrape an FBref standard-stats table.")
    fbref.add_argument("--comp-id", type=int, required=True, help="FBref competition id, e.g. 9 for Premier League")
    fbref.add_argument("--season", required=True, help='e.g. "2023-2024"')
    fbref.add_argument("--comp-slug", required=True, help='e.g. "Premier-League"')
    fbref.add_argument("--output", required=True, help="Output CSV path")
    fbref.add_argument(
        "--hf-clean",
        action="store_true",
        help="Clean the player-name column with the Hugging Face NER model instead of the regex cleaner "
        "(requires transformers/torch — see requirements-nlp.txt).",
    )

    sofascore = subparsers.add_parser("sofascore", help="Scrape SofaScore season stats for a list of player IDs.")
    sofascore.add_argument("--player-ids", required=True, help="Comma-separated SofaScore player IDs, e.g. 12345,67890")
    sofascore.add_argument("--tournament-id", type=int, required=True)
    sofascore.add_argument("--season-id", type=int, required=True)
    sofascore.add_argument("--output", required=True, help="Output CSV path")

    return parser


def main(argv=None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "fbref":
        df = pipeline.export_fbref_standard_stats(
            comp_id=args.comp_id,
            season=args.season,
            comp_slug=args.comp_slug,
            output_path=args.output,
            use_hf_cleaning=args.hf_clean,
        )
        logger.info("Wrote %d rows to %s", len(df), args.output)
        return 0

    if args.command == "sofascore":
        player_ids = [int(pid.strip()) for pid in args.player_ids.split(",") if pid.strip()]
        df = pipeline.export_sofascore_player_stats(
            player_ids=player_ids,
            tournament_id=args.tournament_id,
            season_id=args.season_id,
            output_path=args.output,
        )
        logger.info("Wrote %d rows to %s", len(df), args.output)
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
