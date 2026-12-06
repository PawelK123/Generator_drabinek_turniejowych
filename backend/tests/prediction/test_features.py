"""Testy jednostkowe cech: budowa wierszy uczących z historii meczów."""
import pytest

from app.prediction.features import (
    FEATURE_NAMES,
    FORM_WINDOW,
    HistoricalMatch,
    PlayerForm,
    TrainingRow,
    feature_vector,
    replay_history,
    set_share,
    with_mirrored,
)


def _match(p1, p2, winner, p1_sets, p2_sets, r1=1000.0, r2=1000.0):
    return HistoricalMatch(p1, p2, winner, p1_sets, p2_sets, r1, r2)


# --- cel: udział setów -------------------------------------------------------------


@pytest.mark.parametrize(
    "p1_sets,p2_sets,expected",
    [(3, 2, 0.6), (2, 3, 0.4), (3, 0, 0.95), (0, 3, 0.05), (2, 2, 0.5)],
)
def test_set_share(p1_sets, p2_sets, expected):
    assert set_share(p1_sets, p2_sets) == pytest.approx(expected)


def test_set_share_without_sets_rejected():
    with pytest.raises(ValueError):
        set_share(0, 0)


# --- forma zawodnika ---------------------------------------------------------------


def test_new_player_has_neutral_stats():
    form = PlayerForm()
    assert form.win_rate == 0.5
    assert form.recent_form == 0.5


def test_win_rate_counts_all_matches():
    form = PlayerForm()
    for won in (True, True, False, True):
        form.record(won)
    assert form.win_rate == pytest.approx(0.75)
    assert form.played == 4


def test_recent_form_uses_only_last_window():
    form = PlayerForm()
    for _ in range(6):
        form.record(True)
    for _ in range(FORM_WINDOW):
        form.record(False)
    assert form.recent_form == 0.0  # ostatnie 10 meczów to same porażki
    assert form.win_rate == pytest.approx(6 / (6 + FORM_WINDOW))  # cała historia pamięta wygrane


# --- wektor cech -------------------------------------------------------------------


def test_feature_vector_is_difference_of_player_one_and_two():
    strong = PlayerForm()
    for _ in range(3):
        strong.record(True)
    weak = PlayerForm()
    weak.record(False)

    features = feature_vector(1200.0, 1000.0, strong, weak)

    assert len(features) == len(FEATURE_NAMES) == 3
    assert features == pytest.approx([0.5, 1.0, 1.0])  # 200/400, 1.0-0.0, 1.0-0.0


def test_feature_vector_is_antisymmetric():
    form_a, form_b = PlayerForm(), PlayerForm()
    form_a.record(True)
    form_b.record(False)
    forward = feature_vector(1100.0, 1000.0, form_a, form_b)
    backward = feature_vector(1000.0, 1100.0, form_b, form_a)
    assert backward == pytest.approx([-x for x in forward])


# --- odtwarzanie historii ----------------------------------------------------------


def test_first_match_has_neutral_features():
    rows, _ = replay_history([_match(1, 2, 1, 3, 0, r1=1100.0, r2=1000.0)])

    assert len(rows) == 1
    assert rows[0].features == pytest.approx([0.25, 0.0, 0.0])  # tylko różnica Elo
    assert rows[0].target == pytest.approx(0.95)


def test_later_match_uses_results_of_earlier_ones():
    history = [
        _match(1, 2, 1, 3, 0),  # zawodnik 1 pokonuje 2
        _match(1, 3, 3, 1, 3, r1=1024.0, r2=1000.0),  # zawodnik 3 pokonuje 1
    ]

    rows, forms = replay_history(history)

    # przed drugim meczem: zawodnik 1 ma 100% wygranych, zawodnik 3 jest bez historii (0,5)
    assert rows[1].features == pytest.approx([24.0 / 400.0, 0.5, 0.5])
    assert rows[1].target == pytest.approx(0.25)
    # po obu meczach: zawodnik 1 ma bilans 1:1, zawodnik 3 jedno zwycięstwo
    assert forms[1].win_rate == pytest.approx(0.5)
    assert forms[3].win_rate == pytest.approx(1.0)
    assert forms[2].win_rate == pytest.approx(0.0)


def test_features_do_not_depend_on_the_result_of_the_same_match():
    # ten sam mecz z przeciwnym wynikiem musi dać identyczne cechy (brak "podglądania" wyniku)
    won_rows, _ = replay_history([_match(1, 2, 1, 3, 0, r1=1050.0, r2=980.0)])
    lost_rows, _ = replay_history([_match(1, 2, 2, 0, 3, r1=1050.0, r2=980.0)])

    assert won_rows[0].features == lost_rows[0].features
    assert won_rows[0].target != lost_rows[0].target


def test_empty_history_gives_no_rows():
    rows, forms = replay_history([])
    assert rows == [] and forms == {}


def test_match_without_sets_rejected():
    with pytest.raises(ValueError):
        replay_history([_match(1, 2, 1, 0, 0)])


# --- lustrzane wiersze -------------------------------------------------------------


def test_mirrored_rows_swap_the_players():
    rows = [TrainingRow(features=[0.5, 0.2, -0.1], target=0.7)]

    result = with_mirrored(rows)

    assert len(result) == 2
    assert result[0] == rows[0]
    assert result[1].features == pytest.approx([-0.5, -0.2, 0.1])
    assert result[1].target == pytest.approx(0.3)


def test_mirroring_does_not_modify_input():
    rows = [TrainingRow(features=[0.5, 0.2, -0.1], target=0.7)]
    with_mirrored(rows)
    assert rows[0].features == [0.5, 0.2, -0.1] and rows[0].target == 0.7
