"""Testy integracyjne: mecz o 3. miejsce w drabince pucharowej."""


def third_place_match(api, tournament_id):
    return api.bracket(tournament_id)[(2, 1)]


def test_semifinal_losers_are_moved_to_third_place_match(api):
    players = api.players(4)
    tournament_id = api.tournament(players)
    api.start(tournament_id)
    bracket = api.bracket(tournament_id)
    semi_a, semi_b = bracket[(1, 0)], bracket[(1, 1)]

    api.result(semi_a["id"], api.sets((11, 5), (11, 6), (11, 7)))  # wygrywa zawodnik 1
    third = third_place_match(api, tournament_id)
    assert third["player1_id"] == semi_a["player2_id"]  # przegrany pierwszego półfinału
    assert third["player2_id"] is None

    api.result(semi_b["id"], api.sets((5, 11), (6, 11), (7, 11)))  # wygrywa zawodnik 2
    third = third_place_match(api, tournament_id)
    assert third["player2_id"] == semi_b["player1_id"]  # przegrany drugiego półfinału


def test_tournament_finishes_only_after_the_third_place_match(api):
    players = api.players(4)
    tournament_id = api.tournament(players)
    api.start(tournament_id)
    bracket = api.bracket(tournament_id)
    for key in [(1, 0), (1, 1)]:
        api.result(bracket[key]["id"], api.sets((11, 5), (11, 6), (11, 7)))
    api.result(api.bracket(tournament_id)[(2, 0)]["id"], api.sets((11, 5), (11, 6), (11, 7)))  # finał

    assert api.get(f"/tournaments/{tournament_id}")["status"] == "in_progress"
    api.get(f"/tournaments/{tournament_id}/final-standings", expected=409)

    api.result(third_place_match(api, tournament_id)["id"], api.sets((11, 5), (11, 6), (11, 7)))
    assert api.get(f"/tournaments/{tournament_id}")["status"] == "finished"


def test_semifinal_cannot_be_changed_after_third_place_match_started(api):
    players = api.players(4)
    tournament_id = api.tournament(players)
    api.start(tournament_id)
    bracket = api.bracket(tournament_id)
    for key in [(1, 0), (1, 1)]:
        api.result(bracket[key]["id"], api.sets((11, 5), (11, 6), (11, 7)))
    api.result(third_place_match(api, tournament_id)["id"], api.sets((11, 5), (11, 6), (11, 7)))

    # mecz o 3. miejsce jest już rozegrany, więc zmiana półfinału zmieniłaby jego uczestników
    api.result(bracket[(1, 0)]["id"], api.sets((5, 11), (5, 11), (5, 11)), expected=409)


def test_semifinal_can_be_corrected_before_third_place_match(api):
    players = api.players(4)
    tournament_id = api.tournament(players)
    api.start(tournament_id)
    bracket = api.bracket(tournament_id)
    semi = bracket[(1, 0)]
    api.result(semi["id"], api.sets((11, 5), (11, 6), (11, 7)))  # wygrywa zawodnik 1
    api.result(semi["id"], api.sets((5, 11), (6, 11), (7, 11)))  # poprawka: wygrywa zawodnik 2

    assert third_place_match(api, tournament_id)["player1_id"] == semi["player1_id"]
    assert api.bracket(tournament_id)[(2, 0)]["player1_id"] == semi["player2_id"]


def test_walkover_in_semifinal_sends_the_other_player_to_third_place(api):
    players = api.players(4)
    tournament_id = api.tournament(players)
    api.start(tournament_id)
    semi = api.bracket(tournament_id)[(1, 0)]
    api.result(semi["id"], {"walkover_winner_id": semi["player1_id"]})
    assert third_place_match(api, tournament_id)["player1_id"] == semi["player2_id"]


def test_no_third_place_match_with_three_players(api):
    players = api.players(3)
    tournament_id = api.tournament(players)
    api.start(tournament_id)
    assert len(api.matches(tournament_id)) == 3
    api.play_out(tournament_id)
    assert api.get(f"/tournaments/{tournament_id}")["status"] == "finished"
    rows = api.get(f"/tournaments/{tournament_id}/final-standings")
    assert [r["rank"] for r in rows] == [1, 2, 3]
