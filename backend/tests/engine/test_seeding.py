import random

import pytest

from app.tournament_engine.seeding.seeding import order_players


def test_random_is_permutation():
    ids = [5, 6, 7, 8, 9]
    result = order_players(ids, "random", rng=random.Random(1))
    assert sorted(result) == sorted(ids)


def test_elo_orders_by_rating_descending():
    ratings = {1: 1000.0, 2: 1200.0, 3: 900.0, 4: 1100.0}
    assert order_players([1, 2, 3, 4], "elo", ratings=ratings) == [2, 4, 1, 3]


def test_elo_ties_are_random_but_stay_below_higher_ratings():
    ratings = {1: 1500.0}  # reszta ma domyślne 1000
    results = {tuple(order_players([1, 2, 3, 4], "elo", ratings=ratings, rng=random.Random(s))) for s in range(30)}
    assert all(r[0] == 1 for r in results)
    assert len(results) > 1  # kolejność reszty jest losowana


def test_elo_without_ratings_is_random_permutation():
    result = order_players([1, 2, 3], "elo", rng=random.Random(3))
    assert sorted(result) == [1, 2, 3]


def test_manual_uses_given_numbers():
    assert order_players([1, 2, 3], "manual", manual_seeds={1: 3, 2: 1, 3: 2}) == [2, 3, 1]


def test_manual_requires_all_numbers():
    with pytest.raises(ValueError):
        order_players([1, 2, 3], "manual", manual_seeds={1: 1, 2: 2})


def test_manual_rejects_duplicates():
    with pytest.raises(ValueError):
        order_players([1, 2], "manual", manual_seeds={1: 1, 2: 1})


def test_unknown_mode():
    with pytest.raises(ValueError):
        order_players([1, 2], "abc")  # type: ignore[arg-type]
