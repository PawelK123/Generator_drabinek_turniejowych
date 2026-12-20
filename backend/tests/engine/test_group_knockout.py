"""Testy awansu z grup do drabinki (grupowo-pucharowy)."""
import pytest

from app.tournament_engine.systems.group_knockout import advancing_seed_order, first_round_clashes
from app.tournament_engine.systems.knockout import build_knockout


def _tables(groups, size):
    """Grupy A, B, C... po `size` zawodników: id to np. 'A1' jako litera + miejsce w tabeli."""
    return [[f"{chr(65 + g)}{place}" for place in range(1, size + 1)] for g in range(groups)]


def _first_round_pairs(order):
    """Pary pierwszej rundy (bez wolnych losów) dla zawodników w danej kolejności rozstawienia."""
    return [
        {m.player1_id, m.player2_id}
        for m in build_knockout(order)
        if m.round == 1 and m.player2_id is not None
    ]


def test_two_groups_play_crosswise():
    order = advancing_seed_order(_tables(2, 4), advance=2)

    pairs = _first_round_pairs(order)

    assert {"A1", "B2"} in pairs and {"B1", "A2"} in pairs
    assert order[:2] == ["A1", "B1"]  # zwycięzcy grup mają najwyższe rozstawienie


def test_first_of_first_group_plays_second_of_last_group():
    order = advancing_seed_order(_tables(4, 4), advance=2)

    pairs = _first_round_pairs(order)

    # 1. z grupy A gra z 2. z grupy D, 1. z B z 2. z C, 1. z C z 2. z B, 1. z D z 2. z A
    assert {"A1", "D2"} in pairs
    assert {"B1", "C2"} in pairs
    assert {"C1", "B2"} in pairs
    assert {"D1", "A2"} in pairs


@pytest.mark.parametrize("groups,advance", [(2, 1), (2, 2), (2, 4), (3, 1), (3, 2), (3, 3), (4, 1), (4, 2), (5, 2), (6, 2), (8, 2)])
def test_no_group_rematch_in_first_round_when_it_can_be_avoided(groups, advance):
    tables = _tables(groups, max(advance, 4))
    order = advancing_seed_order(tables, advance)

    group_of = {pid: pid[0] for table in tables for pid in table}

    assert sorted(order) == sorted(pid for table in tables for pid in table[:advance])
    assert first_round_clashes(order, group_of) == 0


def test_three_groups_two_advance_swaps_runners_up_to_avoid_rematch():
    order = advancing_seed_order(_tables(3, 4), advance=2)

    group_of = {pid: pid[0] for pid in order}
    assert first_round_clashes(order, group_of) == 0
    # zwycięzcy nadal mają najwyższe numery rozstawienia
    assert set(order[:3]) == {"A1", "B1", "C1"}


def test_single_group_rematch_is_unavoidable_but_still_works():
    order = advancing_seed_order(_tables(1, 4), advance=4)

    assert order == ["A1", "A2", "A3", "A4"]


def test_advance_cannot_exceed_smallest_group():
    with pytest.raises(ValueError, match="najmniejsza grupa"):
        advancing_seed_order([["A1", "A2", "A3"], ["B1", "B2"]], advance=3)


def test_at_least_two_players_must_advance():
    with pytest.raises(ValueError):
        advancing_seed_order([["A1", "A2"]], advance=1)
    with pytest.raises(ValueError):
        advancing_seed_order(_tables(2, 3), advance=0)


def test_unequal_group_sizes_use_the_requested_number_per_group():
    order = advancing_seed_order([["A1", "A2", "A3", "A4"], ["B1", "B2", "B3"]], advance=2)

    assert sorted(order) == ["A1", "A2", "B1", "B2"]


def test_clash_is_fixed_by_swapping_lower_places_not_the_group_winners():
    # 3 grupy po 3 osoby, awans 2: wolne losy mają należeć do zwycięzców grup A i B
    tables = [[1, 4, 9], [3, 5, 6], [2, 7, 8]]
    group_of = {pid: g for g, table in enumerate(tables) for pid in table}

    order = advancing_seed_order(tables, 2)

    assert order[:3] == [1, 3, 2]  # zwycięzcy grup zostają na swoich miejscach
    assert first_round_clashes(order, group_of) == 0
