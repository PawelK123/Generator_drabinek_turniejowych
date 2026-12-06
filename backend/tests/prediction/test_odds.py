"""Testy jednostkowe kursów: prawdopodobieństwo -> kurs z marżą."""
import math

import pytest

from app.prediction.odds import (
    MARGIN,
    MAX_PROBABILITY,
    MIN_ODDS,
    MIN_PROBABILITY,
    clip_probability,
    match_odds,
    odds_from_probability,
)


def test_fair_odds_without_margin():
    assert odds_from_probability(0.5, margin=0.0) == pytest.approx(2.0)
    assert odds_from_probability(0.25, margin=0.0) == pytest.approx(4.0)


def test_margin_lowers_the_odds():
    assert odds_from_probability(0.6, margin=0.05) == pytest.approx(1 / (0.6 * 1.05))
    assert odds_from_probability(0.6) < odds_from_probability(0.6, margin=0.0)


def test_default_margin_is_five_percent():
    assert MARGIN == 0.05


def test_implied_probabilities_sum_to_one_plus_margin():
    odds1, odds2 = match_odds(0.6, margin=0.05)
    assert 1 / odds1 + 1 / odds2 == pytest.approx(1.05)


def test_zero_margin_gives_implied_probabilities_summing_to_one():
    odds1, odds2 = match_odds(0.7, margin=0.0)
    assert 1 / odds1 + 1 / odds2 == pytest.approx(1.0)


def test_favourite_has_lower_odds():
    favourite, underdog = match_odds(0.8)
    assert favourite < underdog


def test_equal_chances_give_equal_odds():
    odds1, odds2 = match_odds(0.5)
    assert odds1 == pytest.approx(odds2)


def test_odds_are_symmetric():
    odds1, odds2 = match_odds(0.3)
    mirrored2, mirrored1 = match_odds(0.7)
    assert (odds1, odds2) == (pytest.approx(mirrored1), pytest.approx(mirrored2))


@pytest.mark.parametrize("p", [-3.0, 0.0, 1.0, 1.7, 100.0])
def test_out_of_range_probability_is_clipped(p):
    odds1, odds2 = match_odds(p)
    assert math.isfinite(odds1) and math.isfinite(odds2)
    assert odds1 >= MIN_ODDS and odds2 >= MIN_ODDS


def test_clip_probability_bounds():
    assert clip_probability(-1.0) == MIN_PROBABILITY
    assert clip_probability(2.0) == MAX_PROBABILITY
    assert clip_probability(0.4) == 0.4


def test_odds_never_below_minimum():
    assert odds_from_probability(MAX_PROBABILITY) == MIN_ODDS


def test_negative_margin_rejected():
    with pytest.raises(ValueError):
        odds_from_probability(0.5, margin=-0.01)


def test_nan_probability_rejected():
    with pytest.raises(ValueError):
        odds_from_probability(float("nan"))
