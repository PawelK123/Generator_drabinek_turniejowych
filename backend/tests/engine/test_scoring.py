import pytest

from app.tournament_engine.scoring import evaluate_race_to, validate_set


@pytest.mark.parametrize("a,b", [(11, 0), (11, 9), (9, 11), (12, 10), (10, 12), (15, 13), (0, 11)])
def test_valid_sets(a, b):
    validate_set(a, b)


@pytest.mark.parametrize("a,b", [(10, 8), (11, 10), (13, 10), (11, 11), (12, 12), (14, 11), (-1, 11), (8, 9)])
def test_invalid_sets(a, b):
    with pytest.raises(ValueError):
        validate_set(a, b)


def test_race_to_3_straight():
    assert evaluate_race_to([(11, 8), (11, 7), (11, 5)], 3) == (3, 0, 1)


def test_race_to_3_five_sets_player2_wins():
    sets = [(11, 8), (5, 11), (11, 9), (7, 11), (9, 11)]
    assert evaluate_race_to(sets, 3) == (2, 3, 2)


def test_race_to_2():
    assert evaluate_race_to([(9, 11), (11, 5), (11, 4)], 2) == (2, 1, 1)


def test_unfinished_match_rejected():
    with pytest.raises(ValueError):
        evaluate_race_to([(11, 8), (11, 7)], 3)


def test_set_after_match_decided_rejected():
    with pytest.raises(ValueError):
        evaluate_race_to([(11, 8), (11, 7), (11, 5), (11, 2)], 3)


def test_invalid_set_inside_match_reports_set_number():
    with pytest.raises(ValueError, match="Set 2"):
        evaluate_race_to([(11, 8), (11, 10), (11, 5)], 3)


def test_no_sets_rejected():
    with pytest.raises(ValueError):
        evaluate_race_to([], 3)
