"""System grupowy: podział na grupy i terminarz "każdy z każdym" (czysta logika, bez bazy danych)."""
from dataclasses import dataclass


@dataclass
class GroupMatchSpec:
    group_index: int  # numer grupy w obrębie etapu (od 0)
    round: int  # numer rundy w grupie (od 1)
    position: int  # numer meczu w rundzie (od 0)
    player1_id: int
    player2_id: int


def snake_groups(seeded_player_ids: list[int], n_groups: int) -> list[list[int]]:
    """Dzieli zawodników na grupy "wężem": po dojściu do ostatniej grupy kolejność się odwraca.

    Dla 8 zawodników i 2 grup: [1, 4, 5, 8] oraz [2, 3, 6, 7] (numery rozstawień).
    Każda grupa musi mieć co najmniej 2 zawodników.
    """
    if n_groups < 1:
        raise ValueError("Liczba grup musi wynosić co najmniej 1")
    if len(seeded_player_ids) < 2 * n_groups:
        raise ValueError(
            f"Za mało zawodników na {n_groups} grup(y): w każdej grupie muszą być co najmniej 2 osoby"
        )
    groups: list[list[int]] = [[] for _ in range(n_groups)]
    for i, player_id in enumerate(seeded_player_ids):
        cycle, pos = divmod(i, n_groups)
        groups[pos if cycle % 2 == 0 else n_groups - 1 - pos].append(player_id)
    return groups


def round_robin_rounds(player_ids: list[int]) -> list[list[tuple[int, int]]]:
    """Terminarz metodą koła: lista rund, każda z parami (zawodnik 1, zawodnik 2).

    Przy nieparzystej liczbie zawodników w każdej rundzie ktoś pauzuje (bez meczu).
    """
    players: list[int | None] = list(player_ids)
    if len(players) % 2:
        players.append(None)  # "pauza"
    n = len(players)
    rounds = []
    for r in range(n - 1):
        pairs = []
        for i in range(n // 2):
            a, b = players[i], players[n - 1 - i]
            if a is None or b is None:
                continue
            if i == 0 and r % 2 == 1:  # na zmianę gospodarz/gość dla zawodnika stałego
                a, b = b, a
            pairs.append((a, b))
        rounds.append(pairs)
        players = [players[0]] + [players[-1]] + players[1:-1]  # obrót bez pierwszego
    return rounds


def build_round_robin(groups: list[list[int]]) -> list[GroupMatchSpec]:
    """Wszystkie mecze etapu grupowego dla podanych grup."""
    specs = []
    for g, members in enumerate(groups):
        for r, pairs in enumerate(round_robin_rounds(members), start=1):
            for p, (a, b) in enumerate(pairs):
                specs.append(GroupMatchSpec(g, r, p, a, b))
    return specs
