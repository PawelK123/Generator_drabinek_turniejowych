"""Testy jednostkowe symulacji historii używanej przez skrypt porównania modeli."""
from experiments.run_evaluation import simulate_history


def test_simulated_history_has_requested_length_and_valid_matches():
    history = simulate_history(seed=1, matches=60)

    assert len(history) == 60
    for match in history:
        assert match.player1_id != match.player2_id
        assert match.winner_id in (match.player1_id, match.player2_id)
        assert max(match.p1_sets, match.p2_sets) == 3  # mecz do 3 wygranych setów


def test_simulated_history_is_reproducible_and_changes_rankings():
    first = simulate_history(seed=3, matches=40)
    second = simulate_history(seed=3, matches=40)

    assert first == second
    assert first[0].rating1_before == first[0].rating2_before == 1000.0
    assert any(m.rating1_before != 1000.0 for m in first[10:])  # Elo zmienia się w czasie
