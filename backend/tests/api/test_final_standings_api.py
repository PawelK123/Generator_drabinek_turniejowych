"""Testy integracyjne: klasyfikacja końcowa zakończonego turnieju."""
ROUND_ROBIN_TWO_GROUPS = [{"type": "round_robin", "sets_to_win": 3, "groups": 2}]


def test_final_standings_unavailable_before_the_end(api):
    tournament_id = api.tournament(api.players(4))
    api.get(f"/tournaments/{tournament_id}/final-standings", expected=409)  # szkic
    api.start(tournament_id)
    api.get(f"/tournaments/{tournament_id}/final-standings", expected=409)  # w trakcie


def test_knockout_final_standings_separate_third_and_fourth_place(api):
    players = api.players(4)
    tournament_id = api.tournament(players)
    api.start(tournament_id)
    api.play_out(tournament_id)

    rows = api.get(f"/tournaments/{tournament_id}/final-standings")
    assert [(r["rank"], r["shared"]) for r in rows] == [(1, False), (2, False), (3, False), (4, False)]
    assert [r["note"] for r in rows] == [
        "Zwycięzca", "Finał", "Wygrał mecz o 3. miejsce", "Przegrał mecz o 3. miejsce"
    ]
    assert sorted(r["player_id"] for r in rows) == sorted(players)


def test_final_standings_show_elo_change_in_the_tournament(api):
    players = api.players(4)
    tournament_id = api.tournament(players)
    api.start(tournament_id)
    api.play_out(tournament_id)

    rows = {r["player_id"]: r for r in api.get(f"/tournaments/{tournament_id}/final-standings")}
    champion = next(r for r in rows.values() if r["rank"] == 1)
    last = next(r for r in rows.values() if r["rank"] == 4)
    assert champion["elo_change"] > 0
    assert last["elo_change"] < 0
    for player_id, row in rows.items():
        assert row["elo_after"] == api.elo(player_id)  # to był jedyny turniej, więc Elo po turnieju = aktualne


def test_five_player_bracket_has_third_place_with_bye_players(api):
    players = api.players(5)
    tournament_id = api.tournament(players)
    api.start(tournament_id)
    api.play_out(tournament_id)

    rows = api.get(f"/tournaments/{tournament_id}/final-standings")
    assert [r["rank"] for r in rows] == [1, 2, 3, 4, 5]
    assert api.get(f"/tournaments/{tournament_id}")["status"] == "finished"


def test_groups_final_standings_share_places_across_groups(api):
    players = api.players(4)
    tournament_id = api.tournament(players, stages=ROUND_ROBIN_TWO_GROUPS)
    api.start(tournament_id)
    api.play_out(tournament_id)

    rows = api.get(f"/tournaments/{tournament_id}/final-standings")
    assert [(r["rank"], r["shared"]) for r in rows] == [(1, True), (1, True), (3, True), (3, True)]
    assert all(r["note"].startswith("Grupa") for r in rows)


def test_unknown_tournament_final_standings_is_404(api):
    api.get("/tournaments/9999/final-standings", expected=404)
