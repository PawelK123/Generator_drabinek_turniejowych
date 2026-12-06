import pytest

from app.tournament_engine.systems.knockout import (
    bracket_seed_order,
    bracket_size,
    build_knockout,
    next_slot,
)


def test_bracket_size():
    assert [bracket_size(n) for n in (2, 3, 4, 5, 8, 9, 16, 17)] == [2, 4, 4, 8, 8, 16, 16, 32]


def test_seed_order():
    assert bracket_seed_order(2) == [1, 2]
    assert bracket_seed_order(4) == [1, 4, 3, 2]
    assert bracket_seed_order(8) == [1, 8, 5, 4, 3, 6, 7, 2]  # jedynka na górze, dwójka na samym dole
    order16 = bracket_seed_order(16)
    assert sorted(order16) == list(range(1, 17))
    assert all(order16[i] + order16[i + 1] == 17 for i in range(0, 16, 2))
    assert bracket_seed_order(32) == [
        1, 32, 17, 16, 9, 24, 25, 8, 5, 28, 21, 12, 13, 20, 29, 4,
        3, 30, 19, 14, 11, 22, 27, 6, 7, 26, 23, 10, 15, 18, 31, 2,
    ]  # kolejność podana przez użytkownika


@pytest.mark.parametrize("size", [2, 4, 8, 16, 32, 64])
def test_seed_one_is_first_and_seed_two_is_last(size):
    order = bracket_seed_order(size)
    assert order[0] == 1
    assert order[-2] == 2 or size == 2 or order[-1] == 2  # dwójka w ostatniej parze
    assert 2 in order[-2:]


@pytest.mark.parametrize("size", [4, 8, 16, 32, 64])
def test_when_favourites_win_top_seeds_meet_as_late_as_possible(size):
    players = bracket_seed_order(size)
    rounds = []
    while len(players) > 1:
        rounds.append(players)
        players = [min(players[i], players[i + 1]) for i in range(0, len(players), 2)]
    assert set(rounds[-1]) == {1, 2}  # finał: 1 z 2
    if size >= 8:
        assert set(rounds[-2]) == {1, 2, 3, 4}  # półfinaliści: cztery najwyżej rozstawieni


def test_next_slot():
    assert next_slot(1, 0) == (2, 0, 0)
    assert next_slot(1, 1) == (2, 0, 1)
    assert next_slot(2, 3) == (3, 1, 1)


def test_too_few_players():
    with pytest.raises(ValueError):
        build_knockout([1])


def test_two_players():
    specs = build_knockout([10, 20])
    assert len(specs) == 1
    assert (specs[0].round, specs[0].position) == (1, 0)
    assert (specs[0].player1_id, specs[0].player2_id, specs[0].is_bye) == (10, 20, False)


def test_three_players_one_bye():
    # seedy 1, 2, 3 -> gracze 101, 102, 103
    specs = {(s.round, s.position): s for s in build_knockout([101, 102, 103])}
    assert len(specs) == 3
    assert specs[(1, 0)].is_bye and specs[(1, 0)].player1_id == 101 and specs[(1, 0)].player2_id is None
    assert (specs[(1, 1)].player1_id, specs[(1, 1)].player2_id) == (103, 102)
    assert specs[(2, 0)].player1_id == 101 and specs[(2, 0)].player2_id is None


def test_five_players_byes_and_early_meeting():
    specs = {(s.round, s.position): s for s in build_knockout([1, 2, 3, 4, 5])}
    assert len(specs) == 8  # drabinka na 8 miejsc (7 meczów) i mecz o 3. miejsce
    assert (specs[(3, 1)].player1_id, specs[(3, 1)].player2_id) == (None, None)  # obsadzą go przegrani półfinałów
    assert sum(s.is_bye for s in specs.values()) == 3
    assert (specs[(1, 1)].player1_id, specs[(1, 1)].player2_id) == (5, 4)
    # rozstawieni 2 i 3 mieli wolny los, więc spotykają się od razu w drugiej rundzie
    assert (specs[(2, 1)].player1_id, specs[(2, 1)].player2_id) == (3, 2)
    assert specs[(2, 0)].player1_id == 1 and specs[(2, 0)].player2_id is None


@pytest.mark.parametrize("n", range(2, 41))
def test_structure_for_many_sizes(n):
    ids = list(range(1, n + 1))
    specs = build_knockout(ids)
    size = bracket_size(n)

    has_third_place = n >= 4  # przy 2-3 zawodnikach nie ma dwóch rozegranych półfinałów
    assert len(specs) == size - 1 + (1 if has_third_place else 0)
    assert sum(s.is_bye for s in specs) == size - n
    last_round = max(s.round for s in specs)
    assert any(s.round == last_round and s.position == 1 for s in specs) == has_third_place

    # każdy zawodnik jest w pierwszej rundzie dokładnie raz
    first = [s for s in specs if s.round == 1]
    seen = [s.player1_id for s in first] + [s.player2_id for s in first if s.player2_id is not None]
    assert sorted(seen) == ids

    # wolne losy tylko w pierwszej rundzie, zawsze z jednym zawodnikiem
    for s in specs:
        if s.is_bye:
            assert s.round == 1 and s.player1_id is not None and s.player2_id is None
        elif s.round == 1:
            assert s.player1_id is not None and s.player2_id is not None

    # zawodnik nie występuje dwa razy w tej samej rundzie
    for r in {s.round for s in specs}:
        in_round = [p for s in specs if s.round == r for p in (s.player1_id, s.player2_id) if p is not None]
        assert len(in_round) == len(set(in_round))

    # zawodnik z wolnym losem jest już wpisany do drugiej rundy
    by_pos = {(s.round, s.position): s for s in specs}
    for s in first:
        if s.is_bye and size > 2:
            nr, np_, slot = next_slot(s.round, s.position)
            target = by_pos[(nr, np_)]
            assert (target.player1_id if slot == 0 else target.player2_id) == s.player1_id

    # dwóch najwyżej rozstawionych może się spotkać dopiero w finale
    if n >= 4:
        pos_of = {s.player1_id: s.position for s in first}
        pos_of.update({s.player2_id: s.position for s in first if s.player2_id is not None})
        half = size // 4  # połowa drabinki w pierwszej rundzie (liczona w pozycjach meczów)
        assert pos_of[1] // half != pos_of[2] // half


def test_third_place_match_is_next_to_the_final_and_has_no_players_yet():
    specs = {(s.round, s.position): s for s in build_knockout([1, 2, 3, 4])}
    assert sorted(specs) == [(1, 0), (1, 1), (2, 0), (2, 1)]
    third = specs[(2, 1)]
    assert (third.player1_id, third.player2_id, third.is_bye) == (None, None, False)


def test_no_third_place_match_for_three_players():
    specs = build_knockout([1, 2, 3])
    assert len(specs) == 3  # półfinał z wolnym losem, drugi półfinał i finał
