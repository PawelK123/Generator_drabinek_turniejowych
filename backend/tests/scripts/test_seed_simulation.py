"""Testy jednostkowe symulacji wyników używanej przez skrypt z danymi demonstracyjnymi."""
import random

from app.tournament_engine.scoring import evaluate_race_to
from scripts.seed_demo import simulate_match, simulate_set


def test_simulated_matches_are_always_valid():
    rng = random.Random(1)
    for sets_to_win in (2, 3, 4):
        for _ in range(200):
            sets = simulate_match(rng, 1300, 800, sets_to_win)
            evaluate_race_to(sets, sets_to_win)  # rzuca ValueError przy niepoprawnym wyniku


def test_stronger_player_wins_more_often():
    rng = random.Random(2)
    wins = sum(
        evaluate_race_to(simulate_match(rng, 1300, 800, 3), 3)[2] == 1 for _ in range(300)
    )
    assert wins > 240  # ok. 80% przy tej różnicy siły


def test_simulation_is_reproducible_with_seed():
    first = simulate_match(random.Random(7), 1000, 1000, 3)
    second = simulate_match(random.Random(7), 1000, 1000, 3)
    assert first == second


def test_simulated_set_is_valid_for_both_outcomes():
    rng = random.Random(3)
    for chance in (0.0, 1.0):
        a, b = simulate_set(rng, chance)
        assert (a > b) == (chance == 1.0)
