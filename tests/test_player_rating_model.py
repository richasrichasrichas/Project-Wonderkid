"""Tests for the rating model: normalization, base_overall, potential."""
import math

import pytest

from src.utils.player_overall import (
    Match,
    base_overall,
    current_form_overall,
    normalize_attribute,
    normalize_dataset,
    recent_form_index,
    validate_weights,
)
from src.utils.player_potential import (
    GrowthObservation,
    estimate_potential,
    estimate_potential_heuristic,
    explosion_factor,
    fit_log_growth_curve,
)


def test_normalize_attribute_at_mean_is_center():
    assert normalize_attribute(50, mean=50, std=10) == 50


def test_normalize_attribute_one_std_above_mean():
    assert normalize_attribute(60, mean=50, std=10) == 60  # scale=10 default


def test_normalize_attribute_clamps_to_0_100():
    assert normalize_attribute(1000, mean=50, std=10) == 100
    assert normalize_attribute(-1000, mean=50, std=10) == 0


def test_normalize_attribute_zero_std_returns_center():
    assert normalize_attribute(99, mean=50, std=0) == 50


def test_normalize_dataset_empty():
    assert normalize_dataset([]) == []


def test_validate_weights_rejects_bad_sum():
    with pytest.raises(ValueError):
        validate_weights({"a": 0.5, "b": 0.6})


def test_base_overall_unknown_position_raises():
    with pytest.raises(ValueError):
        base_overall({}, position="GOALKEEPER")


def test_base_overall_missing_attribute_raises():
    with pytest.raises(ValueError):
        base_overall({"finishing": 80}, position="FWD")


def test_base_overall_weighted_average_matches_hand_calc():
    attrs = {
        "finishing": 100, "passing_vision": 0, "dribbling": 0,
        "tackling": 0, "physical": 0, "pace": 0, "positioning": 0,
    }
    # FWD weight for finishing is 0.25 -> only finishing contributes.
    assert base_overall(attrs, "FWD") == pytest.approx(25.0)


def test_recent_form_index_no_matches_is_neutral():
    assert recent_form_index([]) == 50.0


def test_recent_form_index_weights_recent_more():
    matches = [Match(days_ago=0, performance=100), Match(days_ago=1000, performance=0)]
    idx = recent_form_index(matches, lam=0.05)
    assert idx > 50  # the recent, high-performance match dominates


def test_current_form_overall_blends_base_and_form():
    form = current_form_overall(base_ov=60, matches=[], alpha=0.7)
    # no matches -> recent_form_index is neutral (50)
    assert form == pytest.approx(0.7 * 60 + 0.3 * 50)


def test_explosion_factor_bounds():
    assert explosion_factor(10, min_age=15, peak_age=27) == 1.0
    assert explosion_factor(27, min_age=15, peak_age=27) == 0.0
    assert explosion_factor(40, min_age=15, peak_age=27) == 0.0


def test_explosion_factor_monotonically_decreasing():
    ages = [16, 19, 22, 25]
    factors = [explosion_factor(a) for a in ages]
    assert factors == sorted(factors, reverse=True)


def test_heuristic_potential_young_player_has_more_headroom_than_old():
    young = estimate_potential_heuristic(base_ov=60, age=17)
    old = estimate_potential_heuristic(base_ov=60, age=30)
    assert young["potential"] > old["potential"]


def test_heuristic_potential_never_exceeds_100():
    result = estimate_potential_heuristic(base_ov=95, age=16, k=1.0)
    assert result["potential"] <= 100


def test_fit_log_growth_curve_requires_three_observations():
    with pytest.raises(ValueError):
        fit_log_growth_curve([GrowthObservation(18, 5.0), GrowthObservation(19, 4.0)])


def test_fit_log_growth_curve_negative_slope_for_declining_growth():
    obs = [
        GrowthObservation(age=17, overall_delta=6.0),
        GrowthObservation(age=20, overall_delta=3.0),
        GrowthObservation(age=25, overall_delta=1.0),
        GrowthObservation(age=30, overall_delta=-1.0),
    ]
    fit = fit_log_growth_curve(obs)
    assert fit["b1"] < 0  # growth shrinks as age increases, as documented


def test_estimate_potential_orchestrator_falls_back_to_heuristic_without_data():
    result = estimate_potential(base_ov=60, age=20)
    assert result["method"] == "heuristic_log"


def test_estimate_potential_orchestrator_uses_regression_with_enough_data():
    obs = [
        GrowthObservation(age=17, overall_delta=6.0),
        GrowthObservation(age=20, overall_delta=3.0),
        GrowthObservation(age=25, overall_delta=1.0),
        GrowthObservation(age=30, overall_delta=-1.0),
    ]
    result = estimate_potential(base_ov=60, age=20, growth_observations=obs)
    assert result["method"] == "regression_log"
