"""Testy jednostkowe modelu: próg danych, uczenie i przewidywanie."""
import pytest

from app.prediction.features import FEATURE_NAMES, HistoricalMatch
from app.prediction.model import (
    ELO_PRIOR_SLOPE,
    ModelConfig,
    MIN_TRAINING_MATCHES,
    NotEnoughDataError,
    coefficients,
    pairwise_win_probabilities,
    predict_win_probability,
    train,
)
from app.prediction.odds import MAX_PROBABILITY, MIN_PROBABILITY

RATINGS = {1: 800.0, 2: 1000.0, 3: 1200.0, 4: 1400.0}


def _history(repeats=3):
    """Zawodnik o wyższym rankingu zawsze wygrywa (6 par x repeats meczów)."""
    matches = []
    index = 0
    for _ in range(repeats):
        for a in RATINGS:
            for b in RATINGS:
                if a >= b:
                    continue
                low, high = a, b  # ranking rośnie z numerem
                loser_sets = 1 if RATINGS[high] - RATINGS[low] <= 200 else 0
                if index % 2 == 0:  # raz wyższy jako zawodnik 1, raz jako zawodnik 2
                    matches.append(
                        HistoricalMatch(high, low, high, 3, loser_sets, RATINGS[high], RATINGS[low])
                    )
                else:
                    matches.append(
                        HistoricalMatch(low, high, high, loser_sets, 3, RATINGS[low], RATINGS[high])
                    )
                index += 1
    return matches


def test_threshold_is_fifteen_matches():
    assert MIN_TRAINING_MATCHES == 10


def test_too_few_matches_rejected():
    history = _history()[: MIN_TRAINING_MATCHES - 1]
    with pytest.raises(NotEnoughDataError) as error:
        train(history)
    assert error.value.available == MIN_TRAINING_MATCHES - 1
    assert error.value.required == MIN_TRAINING_MATCHES


def test_empty_history_rejected():
    with pytest.raises(NotEnoughDataError) as error:
        train([])
    assert error.value.available == 0


def test_exactly_threshold_trains():
    model = train(_history()[:MIN_TRAINING_MATCHES])
    assert model.training_matches == MIN_TRAINING_MATCHES


def test_stronger_player_is_the_favourite():
    model = train(_history())
    assert predict_win_probability(model, 4, 1, 1400.0, 800.0) > 0.5
    assert predict_win_probability(model, 1, 4, 800.0, 1400.0) < 0.5


def test_bigger_gap_gives_bigger_favourite():
    model = train(_history())
    big_gap = predict_win_probability(model, 4, 1, 1400.0, 800.0)
    small_gap = predict_win_probability(model, 3, 2, 1200.0, 1000.0)
    assert big_gap > small_gap > 0.5


def test_probabilities_of_both_sides_sum_to_one():
    model = train(_history())
    forward = predict_win_probability(model, 3, 2, 1200.0, 1000.0)
    backward = predict_win_probability(model, 2, 3, 1000.0, 1200.0)
    assert forward + backward == pytest.approx(1.0)


def test_equal_unknown_players_get_fifty_fifty():
    # lustrzane wiersze uczące sprawiają, że model nie faworyzuje zawodnika "po lewej"
    model = train(_history())
    assert predict_win_probability(model, 100, 101, 1000.0, 1000.0) == pytest.approx(0.5)


def test_unknown_players_are_handled():
    model = train(_history())
    p = predict_win_probability(model, 100, 101, 1100.0, 900.0)
    assert MIN_PROBABILITY <= p <= MAX_PROBABILITY


@pytest.mark.parametrize("rating1,rating2", [(3000.0, 0.0), (0.0, 3000.0)])
def test_extreme_difference_is_clipped(rating1, rating2):
    model = train(_history())
    p = predict_win_probability(model, 100, 101, rating1, rating2)
    assert MIN_PROBABILITY <= p <= MAX_PROBABILITY


def test_training_is_deterministic():
    first = predict_win_probability(train(_history()), 4, 2, 1400.0, 1000.0)
    second = predict_win_probability(train(_history()), 4, 2, 1400.0, 1000.0)
    assert first == second


def test_coefficients_describe_every_feature():
    result = coefficients(train(_history()))
    assert set(result) == {"intercept", *FEATURE_NAMES}
    assert result["intercept"] == pytest.approx(0.5)  # dane lustrzane: bez przesunięcia


def test_training_does_not_modify_history():
    history = _history()
    before = [(m.player1_id, m.player2_id, m.winner_id, m.p1_sets, m.p2_sets) for m in history]
    train(history)
    after = [(m.player1_id, m.player2_id, m.winner_id, m.p1_sets, m.p2_sets) for m in history]
    assert before == after


# --- ściąganie wag w stronę teorii Elo (Ridge) ---

def test_shrinkage_cannot_be_negative():
    with pytest.raises(ValueError):
        ModelConfig(shrinkage=-1.0)


def test_shrinkage_keeps_prediction_antisymmetric():
    model = train(_history(), ModelConfig(smoothing=5.0, shrinkage=3.0))
    ab = predict_win_probability(model, 1, 4, 800.0, 1400.0)
    ba = predict_win_probability(model, 4, 1, 1400.0, 800.0)
    assert ab + ba == pytest.approx(1.0, abs=1e-6)
    assert coefficients(model)["intercept"] == pytest.approx(0.5, abs=1e-6)


def test_huge_shrinkage_gives_elo_theory_slope_and_no_other_weights():
    model = train(_history(), ModelConfig(shrinkage=1e9))
    weights = coefficients(model)
    assert weights["elo_diff"] == pytest.approx(ELO_PRIOR_SLOPE, abs=1e-3)
    assert weights["win_rate_diff"] == pytest.approx(0.0, abs=1e-3)
    assert weights["form_diff"] == pytest.approx(0.0, abs=1e-3)


def test_stronger_shrinkage_pulls_elo_weight_toward_theory():
    # w danych wyższy ranking ZAWSZE wygrywa, więc bez ściągania waga Elo jest dużo większa niż w teorii
    free = coefficients(train(_history(), ModelConfig(features=("elo_diff",))))["elo_diff"]
    shrunk = coefficients(
        train(_history(), ModelConfig(features=("elo_diff",), shrinkage=20.0))
    )["elo_diff"]
    assert free > ELO_PRIOR_SLOPE
    assert ELO_PRIOR_SLOPE < shrunk < free


def test_pairwise_probabilities_agree_with_single_predictions():
    model = train(_history())

    table = pairwise_win_probabilities(model, RATINGS, sets_to_win=3)

    assert len(table) == 12  # 4 zawodników = 6 par w obie strony
    for (a, b), p in table.items():
        assert p == pytest.approx(
            predict_win_probability(model, a, b, RATINGS[a], RATINGS[b], sets_to_win=3)
            if a < b
            else 1.0 - predict_win_probability(model, b, a, RATINGS[b], RATINGS[a], sets_to_win=3)
        )
        assert p + table[(b, a)] == pytest.approx(1.0)
    assert table[(4, 1)] > 0.5 > table[(1, 4)]  # wyższy ranking jest faworytem


def test_pairwise_probabilities_of_a_single_player_are_empty():
    assert pairwise_win_probabilities(train(_history()), {1: 1000.0}, sets_to_win=3) == {}
