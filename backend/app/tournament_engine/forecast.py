"""Prognoza turnieju pucharowego: szanse każdego zawodnika na wygranie kolejnych rund (czysta logika).

Szanse liczymy dokładnie, bez losowania. Zawodnik wygrywa mecz rundy r, jeśli wygrał swoją
część drabinki (rundy 1..r-1) i pokonał rywala, który wygrał sąsiednią część. Szansa na mecz
z konkretnym rywalem pochodzi z podanej funkcji win_probability (np. z modelu z aplikacji),
a szansa, że to właśnie ten rywal się pojawi, wynika z jego wcześniejszych rund.
"""
from collections.abc import Callable

__all__ = ["knockout_chances"]


def knockout_chances(
    first_round: list[tuple[int, int | None]],
    win_probability: Callable[[int, int], float],
) -> dict[int, list[float]]:
    """Szanse zawodników na wygranie każdej rundy drabinki.

    first_round to mecze pierwszej rundy w kolejności drabinki (pozycja 0, 1, ...); para
    (a, None) oznacza wolny los. Liczba meczów musi być potęgą dwójki. win_probability(a, b)
    to szansa zawodnika a na wygraną z b (zakładamy, że szansa b to 1 - ta wartość).

    Zwraca dla każdego zawodnika listę długości liczby rund: element r to szansa wygrania
    meczu w rundzie r + 1 (ostatni element to szansa na wygranie całego turnieju). Wolny los
    liczy się jako wygrana pierwszej rundy z szansą 1.
    """
    matches = len(first_round)
    if matches < 1 or matches & (matches - 1):
        raise ValueError("Liczba meczów pierwszej rundy musi być potęgą dwójki")
    rounds = matches.bit_length()  # 1 mecz = 1 runda, 2 = 2 rundy, 4 = 3 rundy ...

    players = {p for pair in first_round for p in pair if p is not None}
    chances = {player: [0.0] * rounds for player in players}

    # winners[i] = szanse zawodników na wygranie i-tego meczu bieżącej rundy
    winners: list[dict[int, float]] = []
    for a, b in first_round:
        if b is None:
            winners.append({a: 1.0})
        else:
            p = win_probability(a, b)
            winners.append({a: p, b: 1.0 - p})
    for player, p in (item for match in winners for item in match.items()):
        chances[player][0] = p

    for round_index in range(1, rounds):
        next_winners: list[dict[int, float]] = []
        for left, right in zip(winners[0::2], winners[1::2]):
            merged: dict[int, float] = {}
            for mine, rivals in ((left, right), (right, left)):
                for player, reach in mine.items():
                    merged[player] = reach * sum(
                        rival_reach * win_probability(player, rival)
                        for rival, rival_reach in rivals.items()
                    )
            next_winners.append(merged)
        winners = next_winners
        for player, p in (item for match in winners for item in match.items()):
            chances[player][round_index] = p
    return chances
