"""Testy systemu grupowo-pucharowego: grupy, potem drabinka zbudowana z tabel."""
import pytest

TWO_GROUPS_THEN_CUP = [
    {"type": "round_robin", "sets_to_win": 3, "groups": 2, "advance": 2},
    {"type": "knockout", "sets_to_win": 3},
]


def _stage_matches(api, tournament_id, stage_index):
    matches = api.matches(tournament_id)
    stage_ids = sorted({m["stage_id"] for m in matches})
    return [m for m in matches if m["stage_id"] == stage_ids[stage_index]]


def _play_groups(api, tournament_id):
    """Rozgrywa cały etap grupowy: wygrywa zawodnik z niższym id."""
    for match in api.matches(tournament_id):
        if match["status"] == "scheduled" and match["group_id"] is not None:
            if match["player1_id"] < match["player2_id"]:
                body = api.sets((11, 5), (11, 5), (11, 5))
            else:
                body = api.sets((5, 11), (5, 11), (5, 11))
            api.result(match["id"], body)


def _start(api, players=8, stages=None):
    ids = api.players(players)
    tournament_id = api.tournament(ids, stages=stages or TWO_GROUPS_THEN_CUP)
    api.start(tournament_id)
    return ids, tournament_id


def test_start_creates_only_group_matches(api):
    ids, tournament_id = _start(api)

    matches = api.matches(tournament_id)
    groups = api.get(f"/tournaments/{tournament_id}/groups")

    assert len(groups) == 2 and all(len(g["player_ids"]) == 4 for g in groups)
    assert len(matches) == 12  # 2 grupy po 4 zawodników: 6 meczów w każdej
    assert all(m["group_id"] is not None for m in matches)  # drabinki jeszcze nie ma
    assert api.get(f"/tournaments/{tournament_id}")["status"] == "in_progress"


def test_bracket_is_built_from_group_tables_after_the_last_group_match(api):
    ids, tournament_id = _start(api)
    matches = api.matches(tournament_id)
    last = [m for m in matches if m["group_id"] is not None][-1]
    for match in matches:  # wszystko poza ostatnim meczem grupowym
        if match["id"] != last["id"]:
            body = (
                api.sets((11, 5), (11, 5), (11, 5))
                if match["player1_id"] < match["player2_id"]
                else api.sets((5, 11), (5, 11), (5, 11))
            )
            api.result(match["id"], body)
    assert all(m["group_id"] is not None for m in api.matches(tournament_id))  # nadal brak drabinki

    api.result(last["id"], api.sets((11, 5), (11, 5), (11, 5)) if last["player1_id"] < last["player2_id"]
               else api.sets((5, 11), (5, 11), (5, 11)))

    cup = [m for m in api.matches(tournament_id) if m["group_id"] is None]
    assert len(cup) == 4  # 2 półfinały, finał i mecz o 3. miejsce
    tables = {t["name"]: [r["player_id"] for r in t["rows"]] for t in api.get(f"/tournaments/{tournament_id}/standings")}
    a, b = tables["Grupa A"], tables["Grupa B"]
    semis = [{m["player1_id"], m["player2_id"]} for m in cup if m["round"] == 1]
    # 1. z jednej grupy gra z 2. z drugiej
    assert {a[0], b[1]} in semis and {b[0], a[1]} in semis


def test_group_results_are_locked_once_the_bracket_exists(api):
    ids, tournament_id = _start(api)
    _play_groups(api, tournament_id)
    group_match = next(m for m in api.matches(tournament_id) if m["group_id"] is not None)

    result = api.result(group_match["id"], api.sets((11, 9), (11, 9), (11, 9)), expected=409)

    assert "Drabinka została już utworzona" in result["detail"]


def test_whole_tournament_finishes_after_the_final_and_ranks_everyone(api):
    ids, tournament_id = _start(api)
    api.play_out(tournament_id)

    assert api.get(f"/tournaments/{tournament_id}")["status"] == "finished"
    rows = api.get(f"/tournaments/{tournament_id}/final-standings")

    assert sorted(r["player_id"] for r in rows) == sorted(ids)  # wszyscy 8 zawodników
    assert [r["rank"] for r in rows[:4]] == [1, 2, 3, 4]  # uczestnicy drabinki
    losers = rows[4:]
    assert len(losers) == 4 and all(r["rank"] >= 5 for r in losers)
    assert all(r["note"].startswith("Faza grupowa") for r in losers)
    assert not any(r["note"].startswith("Faza grupowa") for r in rows[:4])


def test_odds_work_in_the_bracket_stage(api):
    ids, tournament_id = _start(api)
    _play_groups(api, tournament_id)
    match = next(m for m in api.matches(tournament_id) if m["group_id"] is None and m["status"] == "scheduled")

    odds = api.get(f"/matches/{match['id']}/odds")

    assert odds["match_id"] == match["id"] and odds["sets_to_win"] == 3


def test_advance_cannot_exceed_the_smallest_group(api):
    stages = [
        {"type": "round_robin", "sets_to_win": 3, "groups": 2, "advance": 3},
        {"type": "knockout", "sets_to_win": 3},
    ]
    ids = api.players(4)  # 2 grupy po 2 zawodników
    tournament_id = api.tournament(ids, stages=stages)

    response = api.call("POST", f"/tournaments/{tournament_id}/start", 409, json={})

    assert "najmniejsza grupa" in response["detail"]


def test_groups_before_a_cup_need_the_number_of_advancing_players(api):
    stages = [
        {"type": "round_robin", "sets_to_win": 3, "groups": 2},
        {"type": "knockout", "sets_to_win": 3},
    ]
    tournament_id = api.tournament(api.players(8), stages=stages)

    response = api.call("POST", f"/tournaments/{tournament_id}/start", 409, json={})

    assert "awansujących" in response["detail"]


@pytest.mark.parametrize(
    "stages",
    [
        [{"type": "knockout", "sets_to_win": 3}, {"type": "round_robin", "sets_to_win": 3, "groups": 1}],
        [
            {"type": "round_robin", "sets_to_win": 3, "groups": 2, "advance": 2},
            {"type": "knockout", "sets_to_win": 3},
            {"type": "knockout", "sets_to_win": 3},
        ],
    ],
)
def test_other_multi_stage_layouts_are_rejected(api, stages):
    tournament_id = api.tournament(api.players(8), stages=stages)

    api.call("POST", f"/tournaments/{tournament_id}/start", 409, json={})


def test_three_groups_two_advance_has_byes_and_no_group_rematch(api):
    stages = [
        {"type": "round_robin", "sets_to_win": 3, "groups": 3, "advance": 2},
        {"type": "knockout", "sets_to_win": 3},
    ]
    ids, tournament_id = _start(api, players=9, stages=stages)
    _play_groups(api, tournament_id)

    groups = {g["id"]: set(g["player_ids"]) for g in api.get(f"/tournaments/{tournament_id}/groups")}
    cup = [m for m in api.matches(tournament_id) if m["group_id"] is None]
    first_round = [m for m in cup if m["round"] == 1 and m["result_type"] != "bye"]

    assert len(cup) == 8 - 1 + 1  # drabinka na 8 miejsc (7 meczów) i mecz o 3. miejsce
    assert any(m["result_type"] == "bye" for m in cup)
    for match in first_round:
        same_group = [g for g in groups.values() if {match["player1_id"], match["player2_id"]} <= g]
        assert not same_group
