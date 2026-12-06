import pytest

from app.tournament_engine.rating import expected_score, margin_multiplier, update_ratings


def test_expected_score_equal_and_symmetric():
    assert expected_score(1000, 1000) == pytest.approx(0.5)
    assert expected_score(1200, 1000) + expected_score(1000, 1200) == pytest.approx(1.0)
    assert expected_score(1400, 1000) == pytest.approx(10 / 11)  # różnica 400 = szanse 10:1


@pytest.mark.parametrize(
    "margin,expected_gain",
    [(1, 16.0), (2, 20.0), (3, 24.0)],  # mecz do 3 setów, równe rankingi, K = 32
)
def test_equal_ratings_gain_depends_on_margin(margin, expected_gain):
    g = margin_multiplier(margin, 3)
    new1, new2 = update_ratings(1000, 1000, 1.0, g)
    assert new1 - 1000 == pytest.approx(expected_gain)
    assert new2 - 1000 == pytest.approx(-expected_gain)


def test_zero_sum():
    new1, new2 = update_ratings(1130, 987, 0.0, 1.25)
    assert new1 + new2 == pytest.approx(1130 + 987)


def test_upset_gives_more_than_expected_win():
    upset = update_ratings(900, 1100, 1.0)[0] - 900
    expected = update_ratings(1100, 900, 1.0)[0] - 1100
    assert upset > expected > 0


def test_draw_between_equal_players_changes_nothing():
    assert update_ratings(1000, 1000, 0.5) == (1000, 1000)


def test_draw_moves_ratings_towards_each_other():
    new1, new2 = update_ratings(1100, 1000, 0.5)
    assert new1 < 1100 and new2 > 1000


@pytest.mark.parametrize("n,margins,expected", [
    (2, [1, 2], [1.0, 1.5]),
    (3, [1, 2, 3], [1.0, 1.25, 1.5]),
    (4, [1, 2, 3, 4], [1.0, 1 + 0.5 / 3, 1 + 1.0 / 3, 1.5]),
])
def test_margin_multiplier_scale(n, margins, expected):
    assert [margin_multiplier(m, n) for m in margins] == pytest.approx(expected)


def test_margin_multiplier_edge_cases():
    assert margin_multiplier(0, 3) == 1.0           # remis
    assert margin_multiplier(5, 3) == 1.5           # nie przekracza maksimum
    assert margin_multiplier(3, 3, max_multiplier=1.0) == 1.0  # czyste Elo
