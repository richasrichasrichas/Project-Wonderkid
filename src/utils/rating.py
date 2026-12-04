"""
rating.py

Bridges the raw scraped stats (fbref_scraper / sofascore_scraper output)
with the rating model (player_overall.py / player_potential.py) and the
column shape the GUI (src/__main__.py) expects.

Previously nothing called player_overall.py / player_potential.py from
the pipeline: `pipeline.py` only scraped and cleaned, so the CSV it
wrote never had `base_overall`, `current_form_overall`,
`estimated_potential`, etc. — the exact columns `src/__main__.py`
requires. This module is the missing glue.

Mapping *raw* scraped columns (e.g. FBref's "Performance_Gls") to the
model's semantic attributes (e.g. "finishing") is inherently a curated,
domain judgement call — there's no single correct mapping for every
stats table a caller might scrape. `attribute_map` makes that mapping
an explicit, caller-supplied argument instead of guessing silently.
"""

from __future__ import annotations

from typing import Dict, Optional

import pandas as pd

from .player_overall import POSITION_WEIGHTS, base_overall, normalize_attribute
from .player_potential import estimate_potential

# Attributes the rating model (and the GUI) expect, 0-100 scale.
MODEL_ATTRIBUTES = [
    "finishing", "passing_vision", "dribbling",
    "tackling", "physical", "pace", "positioning",
]

# Final column set the GUI (`src/__main__.py`) requires, see REQUIRED_COLUMNS there.
GUI_REQUIRED_COLUMNS = [
    "player_name", "position", "club", "age",
    "base_overall", "current_form_overall", "estimated_potential",
]


def _normalize_column(series: pd.Series) -> pd.Series:
    """Z-score normalizes a raw numeric column to 0-100 using its own mean/std."""
    values = pd.Series(pd.to_numeric(series, errors="coerce"), index=series.index, dtype="float64")
    mean: float = values.mean()  # type: ignore[assignment]
    std: float = values.std(ddof=1)  # type: ignore[assignment]
    if pd.isna(std) or std == 0:
        return pd.Series([50.0] * len(values), index=series.index)
    return values.apply(lambda v: normalize_attribute(v, mean, std) if pd.notna(v) else 50.0)


def compute_player_ratings(
    df: pd.DataFrame,
    attribute_map: Dict[str, str],
    name_column: str = "player_name",
    position_column: str = "position",
    club_column: str = "club",
    age_column: str = "age",
    normalize_within_position: bool = True,
    growth_observations=None,
) -> pd.DataFrame:
    """
    Turns a raw scraped DataFrame into the rating-model's output shape.

    attribute_map: {model_attribute_name: raw_df_column_name}, e.g.
        {"finishing": "Performance_Gls", "passing_vision": "Expected_xAG", ...}
        Only needs to cover the attributes required for the positions
        present in `df` (see POSITION_WEIGHTS in player_overall.py) —
        rows whose position needs an attribute missing from the map
        raise a clear error rather than silently defaulting.

    name_column / position_column / club_column / age_column: columns
        in `df` already holding those values (rename beforehand with
        `df.rename(columns=...)` if your raw source uses different names).

    normalize_within_position: if True (default), each attribute is
        z-score normalized against players sharing the same position in
        `df` (a fairer comparison group); if False, against the whole
        DataFrame.

    growth_observations: optional List[GrowthObservation] passed through
        to `estimate_potential` (player_potential.py) — when omitted the
        no-history heuristic curve is used.

    Current-Form Overall note: this function has no per-match log, so
    `current_form_overall` is set equal to `base_overall` (the neutral
    case per `current_form_overall()`'s own design — see
    player_overall.py). Pass per-player `Match` lists through
    `player_overall.current_form_overall` yourself first, then overwrite
    the column, if you have match-level data.

    Returns a DataFrame with GUI_REQUIRED_COLUMNS + the normalized
    MODEL_ATTRIBUTES columns, ready for `DataFrame.to_csv(...)` and
    direct use by `src/__main__.py`.
    """
    missing_source_cols = {position_column, age_column, name_column} - set(df.columns)
    if missing_source_cols:
        raise ValueError(f"df is missing required source columns: {missing_source_cols}")

    df = df.copy()
    df[position_column] = df[position_column].astype(str).str.strip()

    unknown_positions = set(df[position_column]) - set(POSITION_WEIGHTS)
    if unknown_positions:
        raise ValueError(
            f"Position(s) {unknown_positions} not in POSITION_WEIGHTS "
            f"(known: {sorted(POSITION_WEIGHTS)}). Map/rename them before calling."
        )

    # Normalize each mapped attribute to 0-100, grouped by position if requested.
    normalized_cols: Dict[str, pd.Series] = {}
    for attr, raw_col in attribute_map.items():
        if raw_col not in df.columns:
            raise ValueError(f"attribute_map references column '{raw_col}' not found in df")
        if normalize_within_position:
            normalized_cols[attr] = df.groupby(position_column)[raw_col].transform(
                lambda s: _normalize_column(s)
            )
        else:
            normalized_cols[attr] = _normalize_column(df[raw_col])

    base_overalls = []
    potentials = []
    for idx, row in df.iterrows():
        position = row[position_column]
        required_attrs = set(POSITION_WEIGHTS[position])
        row_attrs = {attr: normalized_cols[attr].loc[idx] for attr in required_attrs if attr in normalized_cols}
        missing_attrs = required_attrs - set(row_attrs)
        if missing_attrs:
            raise ValueError(
                f"attribute_map is missing attribute(s) {missing_attrs} "
                f"required for position '{position}' (row {idx})"
            )
        base_ov = base_overall(row_attrs, position)
        base_overalls.append(base_ov)

        age = row[age_column]
        potentials.append(estimate_potential(base_ov, age, growth_observations=growth_observations)["potential"])

    out = pd.DataFrame({
        "player_name": df[name_column].values,
        "position": df[position_column].values,
        "club": df[club_column].values if club_column in df.columns else "",
        "age": df[age_column].values,
        "base_overall": base_overalls,
        "current_form_overall": base_overalls,  # no match log available here, see docstring
        "estimated_potential": potentials,
    })
    for attr in MODEL_ATTRIBUTES:
        if attr in normalized_cols:
            out[attr] = normalized_cols[attr].values

    return out
