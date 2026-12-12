"""Testy prognozy turnieju pucharowego: porównanie z pełnym wyliczeniem wszystkich wyników."""
import itertools

import pytest

from app.tournament_engine.forecast import knockout_chances


def _strength_probability(strength):
    return lambda a, b: strength[a] / (strength[a] + strength[b])


def _brute_force_title(first_round, probability):
    """Szansa na tytuł przez sprawdzenie wszystkich możliwych wyników meczów."""
    matches = list(first_round)
    title = {}

    # kolejne rundy: rozgałęziamy się na każdy możliwy wynik wszystkich meczów rundy
    def play(current, weight):
        if len(current) == 1:
            title[current[0]] = title.get(current[0], 0.0) + weight
            return
        pairs = list(zip(current[0::2], current[1::2]))
        for outcome in itertools.product((0, 1), repeat=len(pairs)):
            w, nxt = weight, []
            for (a, b), o in zip(pairs, outcome):
                p = probability(a, b)
                w *= p if o == 0 else 1 - p
                nxt.append(a if o == 0 else b)
            play(nxt, w)

    # pierwsza runda z wolnymi losami
    for outcome in itertools.product((0, 1), repeat=len(matches)):
        w, current = 1.0, []
        for (a, b), o in zip(matches, outcome):
            if b is None:
                if o == 1:
                    w = 0.0
                current.append(a)
            else:
                p = probability(a, b)
                w *= p if o == 0 else 1 - p
                current.append(a if o == 0 else b)
        if w:
            play(current, w)
    return title


def test_equal_players_have_equal_chances():
    chances = knockout_chances([(1, 2), (3, 4)], lambda a, b: 0.5)

    assert chances[1] == pytest.approx([0.5, 0.25])
    assert all(c == pytest.approx([0.5, 0.25]) for c in chances.values())


def test_title_chances_match_full_enumeration():
    strength = {1: 10, 2: 1, 3: 4, 4: 3, 5: 7, 6: 2, 7: 5, 8: 6}
    probability = _strength_probability(strength)
    bracket = [(1, 2), (3, 4), (5, 6), (7, 8)]

    chances = knockout_chances(bracket, probability)

    expected = _brute_force_title(bracket, probability)
    for player, value in expected.items():
        assert chances[player][-1] == pytest.approx(value)
    assert sum(c[-1] for c in chances.values()) == pytest.approx(1.0)


def test_each_round_has_the_right_number_of_survivors():
    strength = {i: i for i in range(1, 9)}
    chances = knockout_chances([(1, 2), (3, 4), (5, 6), (7, 8)], _strength_probability(strength))

    # po 1. rundzie zostaje 4 zawodników, po 2. rundzie 2, po finale 1
    assert [sum(c[r] for c in chances.values()) for r in range(3)] == pytest.approx([4, 2, 1])
    # żeby wygrać półfinał, trzeba wygrać ćwierćfinał
    assert all(c[0] >= c[1] >= c[2] for c in chances.values())


def test_byes_count_as_a_won_first_round():
    probability = _strength_probability({1: 5, 2: 3, 3: 2})
    bracket = [(1, None), (2, 3)]

    chances = knockout_chances(bracket, probability)

    assert chances[1][0] == 1.0
    assert sum(c[-1] for c in chances.values()) == pytest.approx(1.0)
    expected = _brute_force_title(bracket, probability)
    assert chances[1][-1] == pytest.approx(expected[1])


def test_single_match_is_just_the_match_probability():
    chances = knockout_chances([(1, 2)], lambda a, b: 0.7)

    assert chances[1] == pytest.approx([0.7])
    assert chances[2] == pytest.approx([0.3])


def test_number_of_first_round_matches_must_be_a_power_of_two():
    with pytest.raises(ValueError):
        knockout_chances([(1, 2), (3, 4), (5, 6)], lambda a, b: 0.5)
