"""Testy integracyjne: zmiana nazwy turnieju, usuwanie szkicu, historia meczów zawodnika."""
import pytest


def test_tournament_can_be_renamed_even_after_start(api):
    a, b = api.players(2)
    tournament_id = api.tournament([a, b], name="Stara nazwa")
    renamed = api.call("PATCH", f"/tournaments/{tournament_id}", 200, json={"name": "  Nowa nazwa "})
    assert renamed["name"] == "Nowa nazwa"  # spacje z brzegów obcięte

    api.start(tournament_id)
    api.call("PATCH", f"/tournaments/{tournament_id}", 200, json={"name": "Zmieniona w trakcie"})
    assert api.get(f"/tournaments/{tournament_id}")["name"] == "Zmieniona w trakcie"


def test_rename_rejects_empty_name_and_unknown_tournament(api):
    tournament_id = api.tournament([])
    api.call("PATCH", f"/tournaments/{tournament_id}", 422, json={"name": "   "})
    api.call("PATCH", "/tournaments/9999", 404, json={"name": "Coś"})


def test_draft_tournament_can_be_deleted_and_players_stay(api):
    a, b = api.players(2)
    tournament_id = api.tournament([a, b])
    api.call("DELETE", f"/tournaments/{tournament_id}", 204)
    api.get(f"/tournaments/{tournament_id}", expected=404)
    assert api.get("/tournaments") == []
    assert len(api.get("/players")) == 2  # zawodnicy nie znikają razem z turniejem


def test_started_tournament_cannot_be_deleted(api):
    a, b = api.players(2)
    tournament_id = api.tournament([a, b])
    api.start(tournament_id)
    api.call("DELETE", f"/tournaments/{tournament_id}", 409)
    api.get(f"/tournaments/{tournament_id}")  # nadal istnieje


def test_delete_unknown_tournament_is_404(api):
    api.call("DELETE", "/tournaments/9999", 404)


def test_player_history_is_empty_without_matches(api):
    (a,) = api.players(1)
    assert api.get(f"/players/{a}/matches") == []


def test_player_history_shows_result_opponent_and_rating_change(api):
    a, b = api.players(2)
    tournament_id = api.tournament([a, b], name="Liga")
    api.start(tournament_id, seeding="random")
    match = api.matches(tournament_id)[0]
    api.result(match["id"], api.sets((11, 5), (9, 11), (11, 6), (11, 7)))  # zawodnik 1 wygrywa 3:1

    winner, loser = match["player1_id"], match["player2_id"]
    won_entry = api.get(f"/players/{winner}/matches")[0]
    assert won_entry["won"] is True
    assert (won_entry["sets_won"], won_entry["sets_lost"]) == (3, 1)
    assert won_entry["opponent_id"] == loser
    assert won_entry["tournament_name"] == "Liga"
    assert won_entry["rating_before"] == pytest.approx(1000.0)
    assert won_entry["rating_after"] > 1000.0

    lost_entry = api.get(f"/players/{loser}/matches")[0]
    assert lost_entry["won"] is False
    assert (lost_entry["sets_won"], lost_entry["sets_lost"]) == (1, 3)  # z perspektywy przegranego
    assert lost_entry["rating_after"] < lost_entry["rating_before"]


def test_player_history_skips_unplayed_matches_and_byes(api):
    ids = api.players(3)  # 3 zawodników: jeden dostaje wolny los
    tournament_id = api.tournament(ids)
    api.start(tournament_id)
    for player_id in ids:
        assert api.get(f"/players/{player_id}/matches") == []  # nic jeszcze nie rozegrano


def test_player_history_is_ordered_newest_first_across_rounds(api):
    ids = api.players(4)
    tournament_id = api.tournament(ids)
    api.start(tournament_id)
    api.play_out(tournament_id)
    final = api.bracket(tournament_id)[(2, 0)]
    history = api.get(f"/players/{final['winner_id']}/matches")
    assert [m["round"] for m in history] == [2, 1]  # najpierw finał, potem półfinał
    assert all(m["won"] for m in history)


def test_player_history_of_unknown_player_is_404(api):
    api.get("/players/9999/matches", expected=404)


def test_tournament_list_includes_stages_for_showing_format(api):
    a, b = api.players(2)
    tournament_id = api.tournament([a, b])
    listed = api.get("/tournaments")
    assert [t["id"] for t in listed] == [tournament_id]
    detail_stages = api.get(f"/tournaments/{tournament_id}")["stages"]
    assert listed[0]["stages"] == detail_stages
    assert len(listed[0]["stages"]) >= 1
