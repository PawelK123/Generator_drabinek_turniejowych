"""System pucharowy: budowa pełnej drabinki (czysta logika, bez bazy danych).

Drabinka ma rozmiar będący potęgą dwójki (4, 8, 16, ...). Jeśli zawodników jest mniej,
najwyżej rozstawieni dostają wolny los (bye) w pierwszej rundzie i od razu awansują.
Mecze są numerowane od zera w obrębie rundy, a zwycięzca meczu (runda r, pozycja p)
trafia do meczu (runda r+1, pozycja p // 2) na miejsce p % 2 (0 = player1, 1 = player2).

Od 4 zawodników jest też mecz o 3. miejsce: leży w ostatniej rundzie na pozycji 1 (finał ma
pozycję 0), a trafiają do niego przegrani półfinałów, na miejsce p % 2 jak zwycięzcy.
"""
from dataclasses import dataclass


@dataclass
class MatchSpec:
    round: int
    position: int
    player1_id: int | None = None
    player2_id: int | None = None
    is_bye: bool = False  # wolny los: player1 awansuje bez gry, player2 jest pusty


# mecz o 3. miejsce leży w ostatniej rundzie obok finału (finał ma pozycję 0)
THIRD_PLACE_POSITION = 1

# tyle zawodników trzeba, żeby oba półfinały były prawdziwymi meczami (bez wolnego losu)
MIN_PLAYERS_FOR_THIRD_PLACE = 4


def bracket_size(n_players: int) -> int:
    """Najmniejsza potęga dwójki, która mieści wszystkich zawodników."""
    size = 2
    while size < n_players:
        size *= 2
    return size


def bracket_seed_order(size: int) -> list[int]:
    """Kolejność rozstawień w pierwszej rundzie, np. dla 8: [1, 8, 5, 4, 3, 6, 7, 2].

    Sąsiednie dwa numery tworzą parę (1-8, 5-4, 3-6, 7-2), a każda para daje w sumie size + 1.
    Najwyżej rozstawieni spotykają się najpóźniej: numer 1 jest na samej górze drabinki, numer 2
    na samym dole (jak w drabinkach tenisowych), więc zagrają ze sobą dopiero w finale.
    Faworyci naprzemiennie stoją na górze i na dole pary: dla 32 to
    1-32, 17-16, 9-24, 25-8, 5-28, 21-12, 13-20, 29-4, 3-30, 19-14, 11-22, 27-6, 7-26, 23-10, 15-18, 31-2.
    """
    order = [1]
    while len(order) < size:
        total = len(order) * 2 + 1
        # parzyste miejsca: (numer, przeciwnik), nieparzyste: (przeciwnik, numer)
        order = [
            x
            for index, seed in enumerate(order)
            for x in ((seed, total - seed) if index % 2 == 0 else (total - seed, seed))
        ]
    return order


def next_slot(round_: int, position: int) -> tuple[int, int, int]:
    """Gdzie trafia zwycięzca: (następna runda, pozycja meczu, miejsce 0 lub 1)."""
    return round_ + 1, position // 2, position % 2


def build_knockout(seeded_player_ids: list[int]) -> list[MatchSpec]:
    """Buduje wszystkie mecze drabinki. Wejście: id zawodników od rozstawienia nr 1."""
    n = len(seeded_player_ids)
    if n < 2:
        raise ValueError("Drabinka wymaga co najmniej 2 zawodników")

    size = bracket_size(n)
    rounds = size.bit_length() - 1  # log2(size)

    specs: dict[tuple[int, int], MatchSpec] = {}
    for r in range(1, rounds + 1):
        for p in range(size // (2 ** r)):
            specs[(r, p)] = MatchSpec(round=r, position=p)

    # pierwsza runda: numer rozstawienia większy niż liczba zawodników = wolny los
    order = bracket_seed_order(size)
    for p in range(size // 2):
        seed_a, seed_b = order[2 * p], order[2 * p + 1]
        spec = specs[(1, p)]
        if max(seed_a, seed_b) > n:
            # wolny los: w meczu zostaje tylko zawodnik z niższym numerem (nie zależy od kolejności w parze)
            spec.player1_id = seeded_player_ids[min(seed_a, seed_b) - 1]
            spec.is_bye = True
            nr, np_, slot = next_slot(1, p)
            target = specs[(nr, np_)]
            if slot == 0:
                target.player1_id = spec.player1_id
            else:
                target.player2_id = spec.player1_id
        else:
            spec.player1_id = seeded_player_ids[seed_a - 1]
            spec.player2_id = seeded_player_ids[seed_b - 1]

    if n >= MIN_PLAYERS_FOR_THIRD_PLACE:
        specs[(rounds, THIRD_PLACE_POSITION)] = MatchSpec(round=rounds, position=THIRD_PLACE_POSITION)

    return sorted(specs.values(), key=lambda s: (s.round, s.position))
