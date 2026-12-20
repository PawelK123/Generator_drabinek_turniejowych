import pytest

from app.tournament_engine.final_standings import KnockoutMatch, group_ranking, knockout_ranking
from app.tournament_engine.standings import MatchResult, Standing, compute_standings


def ranks(result):
    return [(r.player_id, r.rank, r.shared) for r in result]


def test_knockout_of_eight_shares_third_and_fifth_places():
    # runda 1: 1>8, 4>5, 2>7, 3>6; półfinały: 1>4, 2>3; finał: 1>2
    matches = [
        KnockoutMatch(1, 1, 8, 1), KnockoutMatch(1, 4, 5, 4),
        KnockoutMatch(1, 2, 7, 2), KnockoutMatch(1, 3, 6, 3),
        KnockoutMatch(2, 1, 4, 1), KnockoutMatch(2, 2, 3, 2),
        KnockoutMatch(3, 1, 2, 1),
    ]
    seeds = {pid: pid for pid in range(1, 9)}
    result = knockout_ranking(matches, seeds)

    assert ranks(result) == [
        (1, 1, False),
        (2, 2, False),
        (3, 3, True), (4, 3, True),
        (5, 5, True), (6, 5, True), (7, 5, True), (8, 5, True),
    ]
    assert [r.note for r in result][:4] == ["Zwycięzca", "Finał", "Półfinał", "Półfinał"]
    assert result[4].note == "Ćwierćfinał"


def test_knockout_with_bye_does_not_count_bye_as_a_loss():
    # 3 zawodników: 1 ma wolny los, 2 gra z 3, w finale 1 wygrywa
    matches = [
        KnockoutMatch(1, 1, None, 1, is_bye=True),
        KnockoutMatch(1, 2, 3, 2),
        KnockoutMatch(2, 1, 2, 1),
    ]
    result = knockout_ranking(matches, {1: 1, 2: 2, 3: 3})
    assert ranks(result) == [(1, 1, False), (2, 2, False), (3, 3, False)]
    assert result[2].note == "Półfinał"


def test_knockout_ranking_requires_played_final():
    matches = [KnockoutMatch(1, 1, 2, 1), KnockoutMatch(2, 1, None, None)]
    with pytest.raises(ValueError):
        knockout_ranking(matches, {})


def test_standings_mark_players_that_nothing_separates():
    # nikt z nikim nie zagrał: zawodnicy 1 i 2 mają wszystko po równo, więc dzielą miejsce
    table = compute_standings([1, 2], [])
    assert [s.tied_with_previous for s in table] == [False, True]


def test_standings_head_to_head_is_not_a_tie():
    res = [MatchResult(1, 2, 1, [(11, 5), (11, 5), (11, 5)])]
    table = compute_standings([1, 2], res)
    assert [s.tied_with_previous for s in table] == [False, False]


def standing(player_id, points, tied=False):
    return Standing(player_id=player_id, points=points, tied_with_previous=tied)


def test_single_group_ranking_shares_place_on_tie():
    table = [standing(1, 6), standing(2, 4), standing(3, 4, tied=True), standing(4, 2)]
    result = group_ranking([("Grupa A", table)], {1: 1, 2: 2, 3: 3, 4: 4})
    assert ranks(result) == [(1, 1, False), (2, 2, True), (3, 2, True), (4, 4, False)]
    assert result[0].note == "6 pkt"


def test_several_groups_share_same_place_across_groups():
    a = [standing(1, 4), standing(2, 2)]
    b = [standing(3, 4), standing(4, 2)]
    result = group_ranking([("Grupa A", a), ("Grupa B", b)], {1: 1, 2: 4, 3: 2, 4: 3})
    # dwóch zwycięzców grup dzieli 1. miejsce, więc kolejne miejsce to 3.
    assert ranks(result) == [(1, 1, True), (3, 1, True), (4, 3, True), (2, 3, True)]
    assert result[0].note == "Grupa A: 4 pkt"


def test_third_place_match_separates_third_and_fourth_place():
    matches = [
        KnockoutMatch(1, 1, 4, 1), KnockoutMatch(1, 2, 3, 2),
        KnockoutMatch(2, 1, 2, 1, position=0),  # finał
        KnockoutMatch(2, 4, 3, 3, position=1),  # mecz o 3. miejsce wygrywa zawodnik 3
    ]
    result = knockout_ranking(matches, {1: 1, 2: 2, 3: 3, 4: 4})
    assert ranks(result) == [(1, 1, False), (2, 2, False), (3, 3, False), (4, 4, False)]
    assert [r.note for r in result][2:] == ["Wygrał mecz o 3. miejsce", "Przegrał mecz o 3. miejsce"]


def test_unplayed_third_place_match_is_an_error():
    matches = [
        KnockoutMatch(1, 1, 4, 1), KnockoutMatch(1, 2, 3, 2),
        KnockoutMatch(2, 1, 2, 1, position=0),
        KnockoutMatch(2, 4, 3, None, position=1),
    ]
    with pytest.raises(ValueError):
        knockout_ranking(matches, {})


def test_group_losers_are_ranked_after_the_bracket_players():
    from app.tournament_engine.final_standings import RankedPlayer, with_group_losers
    from app.tournament_engine.standings import Standing

    knockout = [RankedPlayer(1, 1, False, "Zwycięzca"), RankedPlayer(2, 2, False, "Finał")]
    groups = [
        ("Grupa A", [Standing(1, points=6), Standing(3, points=4), Standing(5, points=2)]),
        ("Grupa B", [Standing(2, points=6), Standing(4, points=4), Standing(6, points=2)]),
    ]

    ranked = with_group_losers(knockout, groups, {1, 2}, {i: i for i in range(1, 7)})

    assert ranked[:2] == knockout
    losers = {r.player_id: r for r in ranked[2:]}
    assert set(losers) == {3, 4, 5, 6}
    assert losers[3].rank == losers[4].rank == 3 and losers[3].shared  # drudzy w grupach dzielą 3. miejsce
    assert losers[5].rank == losers[6].rank == 5
    assert losers[3].note.startswith("Faza grupowa")


def test_group_losers_are_not_added_when_everybody_qualified():
    from app.tournament_engine.final_standings import RankedPlayer, with_group_losers
    from app.tournament_engine.standings import Standing

    knockout = [RankedPlayer(1, 1, False, "Zwycięzca"), RankedPlayer(2, 2, False, "Finał")]
    groups = [("Grupa A", [Standing(1, points=2), Standing(2, points=1)])]

    assert with_group_losers(knockout, groups, {1, 2}, {1: 1, 2: 2}) == knockout
