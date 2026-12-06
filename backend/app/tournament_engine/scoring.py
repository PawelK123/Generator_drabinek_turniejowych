"""Zasady punktacji w tenisie stołowym (czysta logika, bez bazy danych)."""

POINTS_TO_WIN_SET = 11


def validate_set(p1: int, p2: int) -> None:
    """Sprawdza, czy wynik seta w małych punktach jest możliwy. Błąd: ValueError."""
    if p1 < 0 or p2 < 0:
        raise ValueError("Liczba punktów nie może być ujemna")
    high, low = max(p1, p2), min(p1, p2)
    if high == low:
        raise ValueError("Set nie może zakończyć się remisem")
    if high < POINTS_TO_WIN_SET:
        raise ValueError("Set kończy się, gdy ktoś zdobędzie co najmniej 11 punktów")
    if high == POINTS_TO_WIN_SET and low > POINTS_TO_WIN_SET - 2:
        raise ValueError("Przy 10:10 gra się do przewagi dwóch punktów (np. 12:10)")
    if high > POINTS_TO_WIN_SET and high - low != 2:
        raise ValueError("Po 10:10 set kończy się przewagą dokładnie dwóch punktów")


def evaluate_race_to(sets: list[tuple[int, int]], sets_to_win: int) -> tuple[int, int, int]:
    """Mecz "do N wygranych setów". Zwraca (sety zawodnika 1, sety zawodnika 2, zwycięzca 1 lub 2).

    Mecz musi być kompletny: ktoś ma dokładnie N setów i nie ma setów po rozstrzygnięciu.
    """
    s1 = s2 = 0
    for number, (a, b) in enumerate(sets, start=1):
        if s1 == sets_to_win or s2 == sets_to_win:
            raise ValueError(f"Mecz był już rozstrzygnięty przed setem {number}")
        try:
            validate_set(a, b)
        except ValueError as exc:
            raise ValueError(f"Set {number}: {exc}") from exc
        if a > b:
            s1 += 1
        else:
            s2 += 1
    if s1 < sets_to_win and s2 < sets_to_win:
        raise ValueError(f"Mecz nie jest zakończony: zwycięzca musi wygrać {sets_to_win} sety")
    return s1, s2, 1 if s1 > s2 else 2
