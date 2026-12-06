"""Kursy bukmacherskie z prawdopodobieństwa wygranej (czysta logika, bez bazy danych).

Uczciwy kurs to 1 / p. Bukmacher dolicza marżę, więc kurs jest niższy:
kurs = 1 / (p * (1 + marża)). Przy marży 5% suma odwrotności kursów obu stron
wynosi 1,05 (a nie 1,00), i ta różnica to zarobek bukmachera.
"""
import math

MARGIN = 0.05

# Prawdopodobieństwo przycinamy: regresja liniowa potrafi wyjść poza 0-1, a przy p bliskim
# 0 lub 1 kurs byłby nieskończony albo bezsensownie niski.
MIN_PROBABILITY = 0.05
MAX_PROBABILITY = 0.95

# Najniższy kurs, jaki pokazujemy (kurs 1,00 oznaczałby brak jakiejkolwiek wygranej).
MIN_ODDS = 1.01

__all__ = [
    "MARGIN",
    "MAX_PROBABILITY",
    "MIN_ODDS",
    "MIN_PROBABILITY",
    "clip_probability",
    "match_odds",
    "odds_from_probability",
]


def clip_probability(p: float) -> float:
    """Przycina prawdopodobieństwo do przedziału MIN_PROBABILITY ... MAX_PROBABILITY."""
    if math.isnan(p):
        raise ValueError("Prawdopodobieństwo nie może być NaN")
    return min(MAX_PROBABILITY, max(MIN_PROBABILITY, p))


def odds_from_probability(p: float, margin: float = MARGIN) -> float:
    """Kurs dla zdarzenia o prawdopodobieństwie p (z marżą bukmachera)."""
    if margin < 0:
        raise ValueError("Marża nie może być ujemna")
    odds = 1.0 / (clip_probability(p) * (1.0 + margin))
    return max(MIN_ODDS, odds)


def match_odds(p1: float, margin: float = MARGIN) -> tuple[float, float]:
    """Kursy na zawodnika 1 i zawodnika 2, gdy zawodnik 1 wygra z prawdopodobieństwem p1."""
    p1 = clip_probability(p1)
    return odds_from_probability(p1, margin), odds_from_probability(1.0 - p1, margin)
