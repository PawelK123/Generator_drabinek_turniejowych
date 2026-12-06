from itertools import combinations

import pytest

from app.tournament_engine.systems.round_robin import (
    build_round_robin,
    round_robin_rounds,
    snake_groups,
)


def test_snake_eight_players_two_groups():
    assert snake_groups(list(range(1, 9)), 2) == [[1, 4, 5, 8], [2, 3, 6, 7]]


def test_snake_nine_players_three_groups():
    assert snake_groups(list(range(1, 10)), 3) == [[1, 6, 7], [2, 5, 8], [3, 4, 9]]


def test_snake_one_group_keeps_everyone():
    assert snake_groups([5, 6, 7], 1) == [[5, 6, 7]]


def test_snake_uneven_sizes_differ_by_at_most_one():
    groups = snake_groups(list(range(1, 12)), 3)
    sizes = sorted(len(g) for g in groups)
    assert sizes[-1] - sizes[0] <= 1 and sum(sizes) == 11


def test_snake_too_few_players_or_bad_groups():
    with pytest.raises(ValueError):
        snake_groups([1, 2, 3], 2)  # w grupie byłaby 1 osoba
    with pytest.raises(ValueError):
        snake_groups([1, 2, 3, 4], 0)


@pytest.mark.parametrize("n", range(2, 13))
def test_everyone_plays_everyone_exactly_once(n):
    ids = list(range(1, n + 1))
    rounds = round_robin_rounds(ids)
    pairs = [frozenset(p) for rnd in rounds for p in rnd]
    assert len(pairs) == n * (n - 1) // 2
    assert set(pairs) == {frozenset(c) for c in combinations(ids, 2)}
    assert len(rounds) == (n - 1 if n % 2 == 0 else n)
    for rnd in rounds:  # nikt nie gra dwa razy w jednej rundzie
        flat = [p for pair in rnd for p in pair]
        assert len(flat) == len(set(flat))


def test_build_round_robin_two_groups():
    specs = build_round_robin([[1, 4, 5, 8], [2, 3, 6, 7]])
    assert len(specs) == 6 + 6
    assert {s.group_index for s in specs} == {0, 1}
    for g, members in enumerate([[1, 4, 5, 8], [2, 3, 6, 7]]):
        in_group = [s for s in specs if s.group_index == g]
        assert {s.player1_id for s in in_group} | {s.player2_id for s in in_group} == set(members)
        # pozycje w rundzie są kolejnymi liczbami od 0
        for r in {s.round for s in in_group}:
            assert sorted(s.position for s in in_group if s.round == r) == list(range(len([x for x in in_group if x.round == r])))
