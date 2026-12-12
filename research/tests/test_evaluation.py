"""Testy jednostkowe porównywania modeli i nowych opcji modelu (konfiguracja, przeliczanie na mecz)."""
import random

import pytest

from experiments.evaluation import (
    VARIANTS,
    Prediction,
    Variant,
    brier_score,
    log_loss,
    evaluate,
    walk_forward,
)
from app.prediction.features import HistoricalMatch, PlayerForm
from app.prediction.model import (
    MIN_TRAINING_MATCHES,
    PRODUCTION_CONFIG,
    ModelConfig,
    coefficients,
    match_win_probability,
    predict_win_probability,
    train,
)
from app.tournament_engine.rating import expected_score

RATINGS = {1: 800.0, 2: 950.0, 3: 1100.0, 4: 1250.0, 5: 1400.0}


def _history(count=40, seed=5):
    """Historia, w której wyższy ranking wygrywa częściej (ale nie zawsze)."""
    rng = random.Random(seed)
    matches = []
    for _ in range(count):
        a, b = rng.sample(list(RATINGS), 2)
        chance_a = expected_score(RATINGS[a], RATINGS[b])
        a_wins = rng.random() < chance_a
        winner = a if a_wins else b
        matches.append(
            HistoricalMatch(a, b, winner, 3 if a_wins else 1, 1 if a_wins else 3, RATINGS[a], RATINGS[b])
        )
    return matches


# --- log-loss ---------------------------------------------------------------------

def test_log_loss_is_ln2_for_coin_flip():
    assert log_loss([Prediction(0.5, 1.0), Prediction(0.5, 0.0)]) == pytest.approx(0.6931, abs=1e-4)


def test_log_loss_is_near_zero_for_confident_correct_predictions():
    assert log_loss([Prediction(0.99, 1.0), Prediction(0.01, 0.0)]) < 0.02


def test_log_loss_punishes_confident_mistakes_harder_than_brier():
    sure_and_wrong = [Prediction(0.95, 0.0)]
    unsure_and_wrong = [Prediction(0.6, 0.0)]
    assert log_loss(sure_and_wrong) > log_loss(unsure_and_wrong)
    # wartość dla pewnej pomyłki (-ln 0,05): ok. 3,0
    assert log_loss(sure_and_wrong) == pytest.approx(2.9957, abs=1e-3)


def test_log_loss_without_predictions_rejected():
    with pytest.raises(ValueError):
        log_loss([])


# --- błąd Briera -------------------------------------------------------------------


def test_brier_is_zero_for_perfect_predictions():
    assert brier_score([Prediction(1.0, 1.0), Prediction(0.0, 0.0)]) == 0.0


def test_brier_is_a_quarter_for_coin_flip():
    assert brier_score([Prediction(0.5, 1.0), Prediction(0.5, 0.0)]) == pytest.approx(0.25)


def test_brier_penalises_confident_mistakes_more():
    assert brier_score([Prediction(0.9, 0.0)]) > brier_score([Prediction(0.6, 0.0)])


def test_brier_without_predictions_rejected():
    with pytest.raises(ValueError):
        brier_score([])


# --- szansa na mecz z szansy na seta ----------------------------------------------


def test_one_set_match_is_the_set_chance():
    assert match_win_probability(0.7, 1) == pytest.approx(0.7)


@pytest.mark.parametrize("sets_to_win", [1, 2, 3, 4])
def test_even_players_have_even_match_chance(sets_to_win):
    assert match_win_probability(0.5, sets_to_win) == pytest.approx(0.5)


def test_known_values():
    assert match_win_probability(0.6, 2) == pytest.approx(0.648)
    assert match_win_probability(0.6, 3) == pytest.approx(0.68256)


def test_longer_match_favours_the_stronger_player_more():
    chances = [match_win_probability(0.6, n) for n in (1, 2, 3, 4)]
    assert chances == sorted(chances) and len(set(chances)) == 4


def test_match_chances_of_both_players_sum_to_one():
    assert match_win_probability(0.65, 3) + match_win_probability(0.35, 3) == pytest.approx(1.0)


def test_zero_sets_to_win_rejected():
    with pytest.raises(ValueError):
        match_win_probability(0.5, 0)


# --- konfiguracja modelu i wygładzanie ---------------------------------------------


def test_config_rejects_bad_values():
    with pytest.raises(ValueError):
        ModelConfig(features=())
    with pytest.raises(ValueError):
        ModelConfig(features=("elo_diff", "kolor_wlosow"))
    with pytest.raises(ValueError):
        ModelConfig(smoothing=-1.0)


def test_model_with_fewer_features_has_fewer_coefficients():
    model = train(_history(), ModelConfig(features=("elo_diff",)))
    assert set(coefficients(model)) == {"intercept", "elo_diff"}


def test_prediction_can_be_converted_to_match_chance():
    model = train(_history())
    as_share = predict_win_probability(model, 5, 1, 1400.0, 800.0)
    as_match = predict_win_probability(model, 5, 1, 1400.0, 800.0, sets_to_win=3)
    assert as_match >= as_share > 0.5  # faworyt jest jeszcze większym faworytem w meczu niż w secie


def test_smoothing_pulls_statistics_towards_one_half():
    plain, smooth = PlayerForm(), PlayerForm(prior=5)
    for form in (plain, smooth):
        form.record(True)
    assert plain.win_rate == 1.0
    assert smooth.win_rate == pytest.approx((1 + 2.5) / 6)
    assert smooth.recent_form == pytest.approx((1 + 2.5) / 6)


def test_smoothed_player_without_history_is_neutral():
    form = PlayerForm(prior=5)
    assert form.win_rate == 0.5 and form.recent_form == 0.5


def test_smoothing_fades_with_more_matches():
    form = PlayerForm(prior=5)
    for _ in range(100):
        form.record(True)
    assert form.win_rate > 0.95


# --- ocena krok po kroku w czasie --------------------------------------------------


def test_walk_forward_predicts_every_match_after_the_start():
    history = _history(count=40)
    predictions = walk_forward(history, VARIANTS[1])
    assert len(predictions) == 40 - MIN_TRAINING_MATCHES


def test_walk_forward_does_not_peek_into_the_future():
    # przewidywania dla pierwszych meczów nie mogą zależeć od meczów, które odbyły się później
    history = _history(count=40)
    short = walk_forward(history[:25], VARIANTS[1])
    full = walk_forward(history, VARIANTS[1])
    assert [p.probability for p in short] == [p.probability for p in full[: len(short)]]


def test_walk_forward_prediction_does_not_depend_on_the_predicted_result():
    history = _history(count=20)
    last = history[-1]
    other_winner = last.player1_id if last.winner_id == last.player2_id else last.player2_id
    flipped = history[:-1] + [
        HistoricalMatch(
            last.player1_id,
            last.player2_id,
            other_winner,  # wynik ostatniego meczu odwrócony
            last.p2_sets,
            last.p1_sets,
            last.rating1_before,
            last.rating2_before,
        )
    ]
    original = walk_forward(history, VARIANTS[1])[-1]
    other = walk_forward(flipped, VARIANTS[1])[-1]
    assert original.probability == other.probability
    assert original.outcome != other.outcome


def test_elo_variant_uses_the_plain_formula():
    history = _history(count=20)
    predictions = walk_forward(history, VARIANTS[0])
    match = history[MIN_TRAINING_MATCHES]
    assert predictions[0].probability == pytest.approx(
        expected_score(match.rating1_before, match.rating2_before)
    )


def test_walk_forward_rejects_too_short_history():
    with pytest.raises(ValueError):
        walk_forward(_history(count=MIN_TRAINING_MATCHES), VARIANTS[1])


def test_evaluate_returns_a_sensible_result_for_every_variant():
    history = _history(count=40)

    results = evaluate(history)

    assert [r.name for r in results] == [v.name for v in VARIANTS]
    assert all(r.predictions == 40 - MIN_TRAINING_MATCHES for r in results)
    assert all(0.0 < r.brier < 0.5 for r in results)
    assert all(0.0 < r.log_loss < 1.0 for r in results)


def test_custom_variant_list_is_supported():
    only_elo = (Variant("Elo", None),)
    assert len(evaluate(_history(count=30), only_elo)) == 1


def test_variant_used_in_the_application_is_part_of_the_comparison():
    # model z aplikacji musi być jednym z porównywanych wariantów, inaczej ocena niczego nie dowodzi
    assert any(v.config == PRODUCTION_CONFIG and v.to_match for v in VARIANTS)


def test_comparison_covers_several_shrinkage_strengths():
    strengths = {v.config.shrinkage for v in VARIANTS if v.config and v.config.shrinkage > 0}
    assert {30.0, 100.0, PRODUCTION_CONFIG.shrinkage} <= strengths


def test_variant_names_are_unique():
    names = [v.name for v in VARIANTS]
    assert len(names) == len(set(names))
