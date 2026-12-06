"""Test integracyjny skryptu z danymi demonstracyjnymi (na bazie w pamięci, nie na prawdziwej)."""
import pytest

from scripts.seed_demo import DEMO_PREFIX, run_seed


def test_seed_creates_data_that_enables_odds(api):
    summary = run_seed(api.client)

    assert summary["players"] == 12
    assert summary["finished_matches"] >= 15
    odds = summary["odds_sample"]
    assert odds["available"] is True
    assert odds["odds_p1"] > 1.0 and odds["odds_p2"] > 1.0
    assert odds["match_id"] == summary["odds_match_id"]

    tournaments = api.get("/tournaments")
    assert len(tournaments) == 5
    assert all(t["name"].startswith(DEMO_PREFIX) for t in tournaments)
    statuses = sorted(t["status"] for t in tournaments)
    assert statuses == ["draft", "finished", "finished", "finished", "in_progress"]


def test_seed_refuses_to_run_twice(api):
    run_seed(api.client)
    players_before = len(api.get("/players"))

    with pytest.raises(RuntimeError):
        run_seed(api.client)

    assert len(api.get("/players")) == players_before  # nic nie zostało dodane
