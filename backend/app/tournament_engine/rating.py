"""Ranking Elo z uwzględnieniem przewagi w setach (czysta logika, bez bazy danych).

Klasyczne Elo: oczekiwany wynik = 1 / (1 + 10^((ranking rywala - mój ranking) / 400)),
a zmiana rankingu = K * (wynik - oczekiwany). Dodatkowo mnożymy zmianę przez współczynnik
zależny od przewagi w setach (modyfikacja własna, inspirowana mnożnikami przewagi
stosowanymi w rankingach drużynowych): od 1.0 (przewaga jednego seta) do
MAX_MARGIN_MULTIPLIER (wygrana bez straty seta). Ustaw MAX_MARGIN_MULTIPLIER = 1.0,
żeby dostać czyste Elo.
"""
from app.tournament_engine.seeding.seeding import DEFAULT_ELO

K_FACTOR = 32.0
MAX_MARGIN_MULTIPLIER = 1.5

__all__ = [
    "DEFAULT_ELO",
    "K_FACTOR",
    "MAX_MARGIN_MULTIPLIER",
    "expected_score",
    "margin_multiplier",
    "update_ratings",
]


def expected_score(rating_a: float, rating_b: float) -> float:
    """Szansa zawodnika A na zwycięstwo (0-1) według różnicy rankingów."""
    return 1.0 / (1.0 + 10 ** ((rating_b - rating_a) / 400.0))


def margin_multiplier(
    set_margin: int, sets_to_win: int, max_multiplier: float = MAX_MARGIN_MULTIPLIER
) -> float:
    """Współczynnik 1.0 ... max_multiplier: przewaga 1 set = 1.0, przewaga N setów (bez straty seta) = max."""
    if sets_to_win <= 1 or set_margin <= 1:
        return 1.0
    margin = min(set_margin, sets_to_win)
    return 1.0 + (max_multiplier - 1.0) * (margin - 1) / (sets_to_win - 1)


def update_ratings(
    rating1: float,
    rating2: float,
    score1: float,
    multiplier: float = 1.0,
    k: float = K_FACTOR,
) -> tuple[float, float]:
    """Nowe rankingi obu zawodników. score1: 1 = wygrał zawodnik 1, 0 = przegrał, 0.5 = remis.

    Zmiana jest taka sama co do wartości dla obu stron (suma rankingów się nie zmienia).
    """
    delta = k * (score1 - expected_score(rating1, rating2)) * multiplier
    return rating1 + delta, rating2 - delta
