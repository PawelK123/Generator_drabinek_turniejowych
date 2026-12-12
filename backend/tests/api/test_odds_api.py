"""Testy integracyjne kursów na mecz (GET /matches/{id}/odds)."""
import pytest

GROUP_STAGE = [{"type": "round_robin", "sets_to_win": 3, "groups": 1}]


def _play_group_where_lower_id_wins(api, player_ids, rounds=3):
    """Turnieje grupowe każdy z każdym (domyślnie 3 razy, więc 6 zawodników ma po 15 meczów).

    Zawsze wygrywa zawodnik o niższym id (czyli "silniejszy").
    """
    for number in range(rounds):
        tournament_id = api.tournament(player_ids, stages=GROUP_STAGE, name=f"Historia {number + 1}")
        api.start(tournament_id)
        for match in api.matches(tournament_id):
            if match["player1_id"] < match["player2_id"]:
                body = api.sets((11, 5), (11, 5), (11, 5))
            else:
                body = api.sets((5, 11), (5, 11), (5, 11))
            api.result(match["id"], body)


def _upcoming(api, tournament_id):
    """Pierwszy nierozegrany mecz, w którym znani są obaj zawodnicy."""
    return next(
        m
        for m in api.matches(tournament_id)
        if m["status"] == "scheduled" and m["player1_id"] and m["player2_id"]
    )


def _odds(api, match_id, expected=200):
    return api.get(f"/matches/{match_id}/odds", expected=expected)


def test_odds_unavailable_without_enough_matches(api):
    tournament_id = api.tournament(api.players(4))
    api.start(tournament_id)
    match = _upcoming(api, tournament_id)

    odds = _odds(api, match["id"])

    assert odds["available"] is False
    assert odds["match_id"] == match["id"]
    assert odds["sets_to_win"] == 3
    assert odds["matches_used"] == 0 and odds["matches_required"] == 10
    assert odds["p1_win_probability"] is None and odds["odds_p1"] is None


def test_odds_available_when_both_players_have_enough_matches(api):
    players = api.players(6)  # 3 razy każdy z każdym: każdy z 6 zawodników ma 15 meczów (próg to 10)
    _play_group_where_lower_id_wins(api, players)
    tournament_id = api.tournament(players[:4], name="Puchar")
    api.start(tournament_id)
    match = _upcoming(api, tournament_id)

    odds = _odds(api, match["id"])

    assert odds["available"] is True
    assert odds["matches_used"] == 15
    assert odds["p1_matches_used"] == 15 and odds["p2_matches_used"] == 15
    assert odds["margin"] == pytest.approx(0.05)
    assert odds["p1_win_probability"] + odds["p2_win_probability"] == pytest.approx(1.0, abs=1e-3)
    first_is_favourite = match["player1_id"] < match["player2_id"]  # niższe id = silniejszy
    favourite_odds = odds["odds_p1"] if first_is_favourite else odds["odds_p2"]
    underdog_odds = odds["odds_p2"] if first_is_favourite else odds["odds_p1"]
    assert 1.0 < favourite_odds < underdog_odds


def test_odds_need_enough_matches_of_each_player_not_of_the_whole_history(api):
    players = api.players(6)
    _play_group_where_lower_id_wins(api, players)  # 45 meczów w historii, ale nowy zawodnik nie ma żadnego
    newcomer = api.players(1)[0]
    tournament_id = api.tournament([players[0], newcomer], name="Debiut")
    api.start(tournament_id)
    match = _upcoming(api, tournament_id)

    odds = _odds(api, match["id"])

    assert odds["available"] is False
    assert odds["matches_used"] == 0 and odds["matches_required"] == 10
    counts = {match["player1_id"]: odds["p1_matches_used"], match["player2_id"]: odds["p2_matches_used"]}
    assert counts[players[0]] == 15 and counts[newcomer] == 0
    assert odds["p1_win_probability"] is None


def test_match_format_is_read_from_the_tournament_settings(api):
    players = api.players(6)
    _play_group_where_lower_id_wins(api, players)

    favourite_chance = {}
    for sets_to_win in (2, 4):
        stages = [{"type": "knockout", "sets_to_win": sets_to_win}]
        tournament_id = api.tournament(players[:2], stages=stages, name=f"Do {sets_to_win}")
        api.start(tournament_id)
        match = _upcoming(api, tournament_id)
        odds = _odds(api, match["id"])
        assert odds["sets_to_win"] == sets_to_win
        first_is_favourite = match["player1_id"] < match["player2_id"]
        favourite_chance[sets_to_win] = (
            odds["p1_win_probability"] if first_is_favourite else odds["p2_win_probability"]
        )

    # im dłuższy mecz, tym pewniejszy faworyt (przy tych samych zawodnikach)
    assert favourite_chance[4] > favourite_chance[2] > 0.5


def test_odds_only_for_matches_that_are_about_to_be_played(api):
    tournament_id = api.tournament(api.players(4))
    api.start(tournament_id)
    bracket = api.bracket(tournament_id)

    _odds(api, bracket[(2, 0)]["id"], expected=409)  # finał czeka na zwycięzców półfinałów

    played = bracket[(1, 0)]
    api.result(played["id"], api.sets((11, 5), (11, 5), (11, 5)))
    _odds(api, played["id"], expected=409)  # mecz już rozegrany


def test_bye_has_no_odds(api):
    tournament_id = api.tournament(api.players(3))
    api.start(tournament_id)
    bye = next(m for m in api.matches(tournament_id) if m["result_type"] == "bye")
    _odds(api, bye["id"], expected=409)


def test_walkovers_are_not_counted_in_history(api):
    players = api.players(6)
    walkover_tournament = api.tournament(players, stages=GROUP_STAGE, name="Walkowery")
    api.start(walkover_tournament)
    for match in api.matches(walkover_tournament):
        api.result(match["id"], {"walkover_winner_id": match["player1_id"]})
    tournament_id = api.tournament(players[:2], name="Po walkowerach")
    api.start(tournament_id)

    odds = _odds(api, _upcoming(api, tournament_id)["id"])

    assert odds["available"] is False
    assert odds["matches_used"] == 0


def test_unknown_match_returns_404(api):
    _odds(api, 99999, expected=404)
