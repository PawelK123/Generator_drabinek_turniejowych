from app.tournament_engine.standings import MatchResult, compute_standings


def won(p1, p2, winner, *sets):
    return MatchResult(p1, p2, winner, list(sets))


def table(ids, results):
    return [(s.player_id, s.points) for s in compute_standings(ids, results)]


def test_points_two_for_win_one_for_loss():
    res = [
        won(1, 2, 1, (11, 5), (11, 5), (11, 5)),
        won(2, 3, 2, (11, 5), (11, 5), (11, 5)),
        won(1, 3, 1, (11, 5), (11, 5), (11, 5)),
    ]
    assert table([1, 2, 3], res) == [(1, 4), (2, 3), (3, 2)]


def test_stats_sets_and_small_points():
    st = compute_standings([1, 2], [won(1, 2, 1, (11, 8), (5, 11), (11, 9), (11, 7))])
    first, second = st
    assert (first.player_id, first.place, first.points) == (1, 1, 2)
    assert (first.wins, first.losses, first.played) == (1, 0, 1)
    assert (first.sets_won, first.sets_lost, first.set_diff) == (3, 1, 2)
    assert (first.small_points_for, first.small_points_against, first.small_points_diff) == (38, 35, 3)
    assert (second.points, second.sets_won, second.sets_lost, second.small_points_diff) == (1, 1, 3, -3)


def test_walkover_gives_zero_points_to_loser_and_no_sets():
    st = compute_standings([1, 2], [MatchResult(1, 2, 1, [], walkover=True)])
    a, b = st
    assert (a.player_id, a.points, b.points) == (1, 2, 0)
    assert a.sets_won == b.sets_won == a.small_points_for == 0
    assert (a.played, b.played, b.losses) == (1, 1, 1)


def test_two_way_tie_decided_by_head_to_head_not_set_diff():
    # A i B mają po 3 pkt; B ma lepszą różnicę setów, ale A wygrał bezpośredni mecz
    res = [
        won(1, 2, 1, (11, 5), (5, 11), (11, 5), (5, 11), (11, 5)),  # A-B 3:2
        won(3, 1, 3, (11, 5), (11, 5), (11, 5)),                    # C-A 3:0
        won(2, 4, 2, (11, 5), (11, 5), (11, 5)),                    # B-D 3:0
        won(3, 4, 3, (11, 5), (11, 5), (11, 5)),                    # C-D 3:0
    ]
    st = compute_standings([1, 2, 3, 4], res)
    pts = {s.player_id: s.points for s in st}
    assert pts[1] == pts[2] == 3
    assert [s.player_id for s in st] == [3, 1, 2, 4]  # A (1) przed B (2) mimo gorszej różnicy setów
    assert {s.player_id: s.set_diff for s in st}[2] > {s.player_id: s.set_diff for s in st}[1]


def test_three_way_tie_uses_set_difference_then_seed():
    res = [
        won(1, 2, 1, (11, 5), (11, 5), (11, 5)),        # A-B 3:0
        won(2, 3, 2, (11, 5), (11, 5), (11, 5), (5, 11)),  # B-C 3:1
        won(3, 1, 3, (11, 5), (11, 5), (5, 11), (5, 11), (11, 5)),  # C-A 3:2
    ]
    st = compute_standings([1, 2, 3], res)
    assert [s.points for s in st] == [3, 3, 3]
    assert st[0].player_id == 1  # A: +3 -1 = +2, najlepsza różnica setów


def test_unplayed_players_ordered_by_seed():
    assert [s.player_id for s in compute_standings([7, 8, 9], [])] == [7, 8, 9]


def test_places_are_sequential():
    st = compute_standings([1, 2, 3, 4], [won(1, 2, 1, (11, 5), (11, 5), (11, 5))])
    assert [s.place for s in st] == [1, 2, 3, 4]
