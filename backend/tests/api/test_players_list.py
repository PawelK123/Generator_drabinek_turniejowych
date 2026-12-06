"""Testy integracyjne listy zawodników (GET /players) z rankingiem Elo."""
import pytest


def test_player_list_shows_elo_and_it_changes_after_a_match(api):
    first, second = api.players(2)
    assert [p["elo"] for p in api.get("/players")] == [pytest.approx(1000.0)] * 2

    tournament_id = api.tournament([first, second])
    api.start(tournament_id, seeding="random")
    match = api.matches(tournament_id)[0]
    api.result(match["id"], api.sets((11, 1), (11, 2), (11, 3)))

    elo_by_id = {p["id"]: p["elo"] for p in api.get("/players")}
    assert elo_by_id[match["player1_id"]] == pytest.approx(1024.0)
    assert elo_by_id[match["player2_id"]] == pytest.approx(976.0)
    # lista pokazuje to samo co szczegóły zawodnika
    assert api.get(f"/players/{first}")["elo"] == pytest.approx(elo_by_id[first])


def test_player_list_with_elo_still_supports_search_and_empty_list(api):
    assert api.get("/players") == []  # brak zawodników: pusta lista bez błędu

    api.call("POST", "/players", 201, json={"first_name": "Jan", "last_name": "Kowalski", "club": "KTS"})
    api.call("POST", "/players", 201, json={"first_name": "Adam", "last_name": "Nowak"})

    found = api.get("/players?search=kowal")
    assert [p["last_name"] for p in found] == ["Kowalski"]
    assert found[0]["club"] == "KTS" and found[0]["elo"] == pytest.approx(1000.0)


def test_player_list_shows_elo_change_in_the_latest_tournament(api):
    first, second, fresh = api.players(3)
    assert api.get(f"/players/{first}")["elo_change"] is None  # bez meczów nie ma zmiany

    def play(player_ids):
        tournament_id = api.tournament(player_ids)
        api.start(tournament_id, seeding="random")
        match = api.matches(tournament_id)[0]
        api.result(match["id"], api.sets((11, 1), (11, 2), (11, 3)))
        return match

    match = play([first, second])
    winner, loser = match["player1_id"], match["player2_id"]
    by_id = {p["id"]: p for p in api.get("/players")}
    assert by_id[winner]["elo_change"] == pytest.approx(24.0)
    assert by_id[loser]["elo_change"] == pytest.approx(-24.0)
    assert by_id[fresh]["elo_change"] is None

    elo_before_second = {p["id"]: p["elo"] for p in api.get("/players")}
    play([first, second])  # drugi turniej: liczy się tylko on, nie suma obu
    after = {p["id"]: p for p in api.get("/players")}
    for player_id in (first, second):
        expected = after[player_id]["elo"] - elo_before_second[player_id]
        assert after[player_id]["elo_change"] == pytest.approx(expected, abs=0.11)
    assert api.get(f"/players/{winner}")["elo_change"] == pytest.approx(after[winner]["elo_change"])
