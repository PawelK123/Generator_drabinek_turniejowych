"""Testy prognozy turnieju pucharowego (GET /tournaments/{id}/forecast)."""
import pytest

from tests.api.test_odds_api import GROUP_STAGE, _play_group_where_lower_id_wins


def _forecast(api, tournament_id, expected=200):
    return api.get(f"/tournaments/{tournament_id}/forecast", expected=expected)


def test_forecast_unavailable_without_enough_matches(api):
    players = api.players(4)
    tournament_id = api.tournament(players)
    api.start(tournament_id)

    forecast = _forecast(api, tournament_id)

    assert forecast["available"] is False
    assert forecast["players"] == []
    assert forecast["matches_required"] == 10
    assert {s["player_id"] for s in forecast["shortages"]} == set(players)
    assert all(s["matches_used"] == 0 for s in forecast["shortages"])


def test_forecast_lists_title_chances_of_all_players(api):
    players = api.players(6)  # niższe id = silniejszy zawodnik, każdy ma 15 meczów historii
    _play_group_where_lower_id_wins(api, players)
    tournament_id = api.tournament(players[:4], name="Puchar")
    api.start(tournament_id)

    forecast = _forecast(api, tournament_id)

    assert forecast["available"] is True
    assert forecast["rounds"] == 2 and forecast["sets_to_win"] == 3
    chances = forecast["players"]
    assert sorted(p["player_id"] for p in chances) == sorted(players[:4])
    assert sum(p["title_probability"] for p in chances) == pytest.approx(1.0, abs=0.01)
    assert chances[0]["player_id"] == players[0]  # najsilniejszy ma największą szansę i jest pierwszy
    assert [p["title_probability"] for p in chances] == sorted(
        (p["title_probability"] for p in chances), reverse=True
    )
    for player in chances:
        first, title = player["round_win_probabilities"]
        assert title == player["title_probability"] and first >= title


def test_forecast_does_not_change_after_results_are_entered(api):
    players = api.players(6)
    _play_group_where_lower_id_wins(api, players)
    tournament_id = api.tournament(players[:4], name="Puchar")
    api.start(tournament_id)
    before = _forecast(api, tournament_id)

    for match in api.matches(tournament_id):
        if match["status"] == "scheduled" and match["player1_id"] and match["player2_id"]:
            api.result(match["id"], api.sets((5, 11), (5, 11), (5, 11)))  # niespodzianka: wygrywa zawodnik 2
            break

    assert _forecast(api, tournament_id) == before


def test_forecast_gives_byes_a_sure_first_round(api):
    players = api.players(6)
    _play_group_where_lower_id_wins(api, players)
    tournament_id = api.tournament(players[:3], name="Trzech")  # 3 zawodników: jeden ma wolny los
    api.start(tournament_id)

    forecast = _forecast(api, tournament_id)

    assert forecast["available"] is True
    assert sum(p["title_probability"] for p in forecast["players"]) == pytest.approx(1.0, abs=0.01)
    assert sum(p["round_win_probabilities"][0] == 1.0 for p in forecast["players"]) == 1


def test_forecast_only_for_knockout_tournaments_that_have_started(api):
    players = api.players(4)
    group_id = api.tournament(players, stages=GROUP_STAGE, name="Grupa")
    api.start(group_id)
    draft_id = api.tournament(players, name="Nierozpoczęty")

    _forecast(api, group_id, expected=409)  # system grupowy
    _forecast(api, draft_id, expected=409)  # brak drabinki przed startem
    _forecast(api, 999999, expected=404)
