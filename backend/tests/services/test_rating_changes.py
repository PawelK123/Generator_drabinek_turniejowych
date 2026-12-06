"""Testy jednostkowe: zmiana Elo zawodnika w jego ostatnim turnieju."""
import pytest

from app.services.rating_service import latest_tournament_change


def test_no_history_gives_no_changes():
    assert latest_tournament_change([]) == {}


def test_change_is_sum_over_all_matches_of_the_tournament():
    rows = [
        (1, 7, 100, 1000.0, 1016.0),  # pierwszy mecz w turnieju
        (3, 7, 100, 1016.0, 1040.0),  # drugi mecz w tym samym turnieju
    ]
    assert latest_tournament_change(rows) == {7: pytest.approx(40.0)}


def test_only_the_latest_tournament_counts():
    rows = [
        (1, 7, 100, 1000.0, 1030.0),  # starszy turniej: pomijamy
        (2, 7, 200, 1030.0, 1010.0),
        (3, 7, 200, 1010.0, 1005.0),
    ]
    assert latest_tournament_change(rows) == {7: pytest.approx(-25.0)}


def test_players_are_independent_and_negative_change_is_kept():
    rows = [
        (1, 1, 100, 1000.0, 1024.0),
        (2, 2, 100, 1000.0, 976.0),
    ]
    assert latest_tournament_change(rows) == {1: pytest.approx(24.0), 2: pytest.approx(-24.0)}


def test_rows_are_ordered_by_history_id_not_by_input_order():
    rows = [
        (3, 7, 100, 1016.0, 1040.0),
        (1, 7, 100, 1000.0, 1016.0),
    ]
    assert latest_tournament_change(rows) == {7: pytest.approx(40.0)}


def test_elo_in_tournament_uses_first_before_and_last_after():
    from app.services.rating_service import elo_in_tournament

    rows = [
        (2, 1, 1016.0, 1030.0),  # zawodnik 1, drugi mecz
        (1, 1, 1000.0, 1016.0),  # zawodnik 1, pierwszy mecz
        (3, 2, 1000.0, 984.0),
    ]
    assert elo_in_tournament(rows) == {1: (1000.0, 1030.0), 2: (1000.0, 984.0)}
    assert elo_in_tournament([]) == {}
