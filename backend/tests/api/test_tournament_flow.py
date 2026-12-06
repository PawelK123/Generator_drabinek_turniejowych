"""Testy integracyjne: turniej pucharowy, wyniki, Elo i system grupowy.

Każdy test wywołuje prawdziwe endpointy API na bazie w pamięci i sprawdza
współpracę tras, serwisów, silnika turnieju i bazy danych.
"""
import pytest


@pytest.fixture
def five_player_cup(api):
    """Rozpoczęty turniej pucharowy na 5 zawodników (3 wolne losy)."""
    players = api.players(5)
    tournament_id = api.tournament(players, name="Puchar 5")
    started = api.start(tournament_id)
    player_of_seed = {e["seed"]: e["player"]["id"] for e in started["entries"]}
    return tournament_id, player_of_seed


# --- start i rozstawienie ----------------------------------------------------------


def test_start_builds_bracket_with_byes(api, five_player_cup):
    tournament_id, player_of_seed = five_player_cup

    assert api.get(f"/tournaments/{tournament_id}")["status"] == "in_progress"
    assert sorted(player_of_seed) == [1, 2, 3, 4, 5]

    matches = api.matches(tournament_id)
    assert len(matches) == 8  # drabinka na 8 miejsc: 4 + 2 + 1, a do tego mecz o 3. miejsce
    byes = [m for m in matches if m["result_type"] == "bye"]
    assert len(byes) == 3
    assert all(m["status"] == "finished" and m["winner_id"] == m["player1_id"] for m in byes)

    bracket = api.bracket(tournament_id)
    assert (bracket[(1, 1)]["player1_id"], bracket[(1, 1)]["player2_id"]) == (
        player_of_seed[4],
        player_of_seed[5],
    )
    # wolny los najwyżej rozstawionego trafia od razu do drugiej rundy
    assert bracket[(2, 0)]["player1_id"] == player_of_seed[1]
    assert bracket[(2, 0)]["player2_id"] is None


def test_start_rules(api, five_player_cup):
    tournament_id, _ = five_player_cup
    extra = api.players(1, prefix="Extra")[0]

    api.start(tournament_id, expected=409)  # drugi start
    api.call("POST", f"/tournaments/{tournament_id}/entries", 409, json={"player_id": extra})

    lonely = api.tournament(api.players(1, prefix="Sam"))
    api.start(lonely, expected=409)  # za mało zawodników
    assert api.get(f"/tournaments/{lonely}")["status"] == "draft"
    assert api.matches(lonely) == []


def test_manual_seeding_sets_first_round_pairs(api):
    players = api.players(4)
    order = [players[3], players[1], players[0], players[2]]
    tournament_id = api.tournament(players)

    api.start(tournament_id, seeding="manual", expected=409)  # brak numerów rozstawienia
    api.call("PUT", f"/tournaments/{tournament_id}/seeds", 422, json={"player_ids": order[:3]})
    api.call("PUT", f"/tournaments/{tournament_id}/seeds", 200, json={"player_ids": order})
    api.start(tournament_id, seeding="manual")

    bracket = api.bracket(tournament_id)
    assert (bracket[(1, 0)]["player1_id"], bracket[(1, 0)]["player2_id"]) == (order[0], order[3])
    assert (bracket[(1, 1)]["player1_id"], bracket[(1, 1)]["player2_id"]) == (order[1], order[2])


# --- wyniki meczów -----------------------------------------------------------------


def test_result_advances_winner_and_can_be_corrected(api, five_player_cup):
    tournament_id, _ = five_player_cup
    match = api.bracket(tournament_id)[(1, 1)]

    result = api.result(match["id"], api.sets((11, 8), (11, 7), (11, 5)))
    assert result["status"] == "finished"
    assert result["winner_id"] == match["player1_id"]
    assert (result["p1_sets"], result["p2_sets"]) == (3, 0)
    assert api.bracket(tournament_id)[(2, 0)]["player2_id"] == match["player1_id"]

    # poprawka (następny mecz jeszcze się nie zaczął): wygrywa drugi zawodnik 3:2
    corrected = api.result(
        match["id"], api.sets((11, 8), (5, 11), (11, 9), (7, 11), (9, 11))
    )
    assert corrected["winner_id"] == match["player2_id"]
    assert len(corrected["sets"]) == 5
    assert api.bracket(tournament_id)[(2, 0)]["player2_id"] == match["player2_id"]


def test_invalid_results_are_rejected(api, five_player_cup):
    tournament_id, _ = five_player_cup
    bracket = api.bracket(tournament_id)
    match = bracket[(1, 1)]

    invalid_payloads = [
        api.sets((11, 8), (11, 7)),  # mecz niezakończony (do 3 wygranych)
        api.sets((11, 8), (11, 7), (11, 5), (11, 2)),  # set po rozstrzygnięciu meczu
        api.sets((11, 8), (11, 10), (11, 5)),  # niemożliwy wynik seta
        {"sets": [{"p1": 11, "p2": 5}] * 3, "walkover_winner_id": 1},  # sety i walkower naraz
        {},
    ]
    for payload in invalid_payloads:
        api.result(match["id"], payload, expected=422)

    three_zero = api.sets((11, 5), (11, 5), (11, 5))
    bye = bracket[(1, 0)]
    api.result(bye["id"], three_zero, expected=409)  # wolny los nie ma wyniku
    api.result(bracket[(3, 0)]["id"], three_zero, expected=409)  # brak rywali


def test_walkover_gives_win_without_sets(api, five_player_cup):
    tournament_id, _ = five_player_cup
    semifinal = api.bracket(tournament_id)[(2, 1)]

    api.result(semifinal["id"], {"walkover_winner_id": 99999}, expected=422)  # obcy zawodnik
    result = api.result(semifinal["id"], {"walkover_winner_id": semifinal["player2_id"]})

    assert result["result_type"] == "walkover"
    assert result["winner_id"] == semifinal["player2_id"]
    assert result["sets"] == [] and result["p1_sets"] is None
    assert api.bracket(tournament_id)[(3, 0)]["player2_id"] == semifinal["player2_id"]


def test_correction_blocked_after_next_match_is_played(api, five_player_cup):
    tournament_id, _ = five_player_cup
    bracket = api.bracket(tournament_id)
    first_round = bracket[(1, 1)]
    three_zero = api.sets((11, 5), (11, 6), (11, 7))

    api.result(first_round["id"], three_zero)
    api.result(bracket[(2, 0)]["id"], three_zero)  # półfinał z jego zwycięzcą

    api.result(first_round["id"], three_zero, expected=409)


def test_knockout_finishes_after_final(api, five_player_cup):
    tournament_id, _ = five_player_cup

    api.play_out(tournament_id)

    assert api.get(f"/tournaments/{tournament_id}")["status"] == "finished"
    final = api.bracket(tournament_id)[(3, 0)]
    assert final["status"] == "finished" and final["winner_id"] is not None
    assert api.get(f"/tournaments/{tournament_id}/standings") == []  # tabele tylko dla grup


# --- ranking Elo -------------------------------------------------------------------


def test_elo_is_updated_and_walkover_does_not_change_it(api):
    first, second = api.players(2)
    tournament_id = api.tournament([first, second])
    api.start(tournament_id, seeding="random")
    match = api.matches(tournament_id)[0]
    winner, loser = match["player1_id"], match["player2_id"]
    assert api.elo(winner) == api.elo(loser) == pytest.approx(1000.0)

    api.result(match["id"], api.sets((11, 1), (11, 2), (11, 3)))  # 3:0 -> mnożnik 1.5
    assert api.elo(winner) == pytest.approx(1024.0)
    assert api.elo(loser) == pytest.approx(976.0)

    api.result(match["id"], {"walkover_winner_id": winner})  # walkower nie zmienia rankingu
    assert api.elo(winner) == pytest.approx(1000.0)
    assert api.elo(loser) == pytest.approx(1000.0)


def test_elo_correction_blocked_when_later_ratings_exist(api):
    first, second = api.players(2)
    three_zero = api.sets((11, 1), (11, 2), (11, 3))

    earlier = api.tournament([first, second], name="Wcześniejszy")
    api.start(earlier, seeding="random")
    earlier_match = api.matches(earlier)[0]
    api.result(earlier_match["id"], three_zero)

    later = api.tournament([first, second], name="Późniejszy")
    api.start(later)
    later_match = api.matches(later)[0]
    api.result(later_match["id"], three_zero)

    # ranking policzony później zależy od starego wyniku, więc jego poprawa jest zablokowana
    api.result(earlier_match["id"], three_zero, expected=409)
    # ostatni mecz zawodników można jeszcze poprawić
    api.result(later_match["id"], api.sets((5, 11), (6, 11), (7, 11)))


# --- system grupowy ----------------------------------------------------------------


def test_groups_snake_distribution_and_round_robin_schedule(api):
    players = api.players(7)
    stages = [{"type": "round_robin", "sets_to_win": 3, "groups": 2}]
    tournament_id = api.tournament(players, stages=stages)
    api.call("PUT", f"/tournaments/{tournament_id}/seeds", 200, json={"player_ids": players})
    api.start(tournament_id, seeding="manual")

    groups = api.get(f"/tournaments/{tournament_id}/groups")
    assert [g["name"] for g in groups] == ["Grupa A", "Grupa B"]
    # podział wężem według rozstawienia: A = 1,4,5; B = 2,3,6,7
    assert groups[0]["player_ids"] == [players[0], players[3], players[4]]
    assert groups[1]["player_ids"] == [players[1], players[2], players[5], players[6]]

    matches = api.matches(tournament_id)
    assert len(matches) == 3 + 6  # każdy z każdym w obu grupach
    for group in groups:
        pairs = [
            frozenset((m["player1_id"], m["player2_id"]))
            for m in matches
            if m["group_id"] == group["id"]
        ]
        assert len(pairs) == len(set(pairs))  # żadna para dwa razy
        assert all(pair <= set(group["player_ids"]) for pair in pairs)


def test_group_standings_and_tournament_finish(api):
    players = api.players(4)
    stages = [{"type": "round_robin", "sets_to_win": 3, "groups": 1}]
    tournament_id = api.tournament(players, stages=stages)
    api.call("PUT", f"/tournaments/{tournament_id}/seeds", 200, json={"player_ids": players})
    api.start(tournament_id, seeding="manual")

    before = api.get(f"/tournaments/{tournament_id}/standings")[0]["rows"]
    assert [row["player_id"] for row in before] == players  # kolejność z rozstawienia
    assert all(row["points"] == 0 and row["played"] == 0 for row in before)

    matches = api.matches(tournament_id)
    assert len(matches) == 6
    for match in matches[:-1]:
        api.result(match["id"], api.sets((11, 5), (11, 5), (11, 5)))
    assert api.get(f"/tournaments/{tournament_id}")["status"] == "in_progress"
    last = matches[-1]
    api.result(last["id"], {"walkover_winner_id": last["player1_id"]})
    assert api.get(f"/tournaments/{tournament_id}")["status"] == "finished"

    rows = api.get(f"/tournaments/{tournament_id}/standings")[0]["rows"]
    # 5 zwykłych meczów po 3 pkt (2 + 1) oraz walkower: 2 pkt dla wygranego, 0 dla przegranego
    assert sum(row["points"] for row in rows) == 5 * 3 + 2
    assert sum(row["played"] for row in rows) == 12
    assert sorted(row["place"] for row in rows) == [1, 2, 3, 4]
    walkover_loser = next(r for r in rows if r["player_id"] == last["player2_id"])
    assert walkover_loser["losses"] >= 1


# --- błędy ---------------------------------------------------------------------------


def test_unknown_ids_return_404(api):
    api.call("POST", "/tournaments/9999/start", 404)
    api.call("GET", "/tournaments/9999/matches", 404)
    api.call("GET", "/tournaments/9999/standings", 404)
    api.call("PUT", "/tournaments/9999/seeds", 404, json={"player_ids": []})
    api.result(99999, api.sets((11, 5), (11, 5), (11, 5)), expected=404)
    api.call("GET", "/players/999999", 404)
