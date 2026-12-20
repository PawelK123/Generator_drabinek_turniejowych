"""System grupowo-pucharowy: kto awansuje z grup i jak trafia do drabinki (czysta logika, bez bazy danych).

Z każdej grupy awansuje tyle samo zawodników (advance). Do drabinki pucharowej wchodzą jako
rozstawieni według miejsca w grupie, a w obrębie tego samego miejsca według kolejności grup:
najpierw zwycięzcy grup (A, B, C, ...), potem drudzy itd. Przy zwykłym rozstawieniu drabinki daje to
pary "krzyżowe": zwycięzca pierwszej grupy gra z drugim z ostatniej grupy, zwycięzca drugiej grupy
z drugim z przedostatniej itd. Zawodnicy z tej samej grupy w miarę możliwości nie spotykają się
w pierwszej rundzie (przy nieparzystej liczbie grup zamieniamy miejscami zawodników z tego samego
miejsca w grupach).
"""
from app.tournament_engine.systems.knockout import bracket_seed_order, bracket_size

__all__ = ["advancing_seed_order", "first_round_clashes"]


def first_round_clashes(order: list[int], group_of: dict[int, int]) -> int:
    """Ile par pierwszej rundy tworzą zawodnicy z tej samej grupy (wolne losy nie liczą się jako pary)."""
    n = len(order)
    seeds = bracket_seed_order(bracket_size(n))
    clashes = 0
    for i in range(0, len(seeds), 2):
        a, b = seeds[i], seeds[i + 1]
        if max(a, b) > n:
            continue  # wolny los
        if group_of[order[a - 1]] == group_of[order[b - 1]]:
            clashes += 1
    return clashes


def advancing_seed_order(tables: list[list[int]], advance: int) -> list[int]:
    """Kolejność rozstawienia zawodników awansujących z grup (od rozstawienia nr 1).

    tables: dla każdej grupy zawodnicy w kolejności z tabeli (pierwszy = zwycięzca grupy).
    advance: ilu zawodników z każdej grupy awansuje (musi mieścić się w każdej grupie).
    """
    if advance < 1:
        raise ValueError("Z każdej grupy musi awansować co najmniej 1 zawodnik")
    smallest = min(len(table) for table in tables)
    if advance > smallest:
        raise ValueError(
            f"Z grupy awansuje {advance} zawodników, a najmniejsza grupa ma ich tylko {smallest}"
        )
    if advance * len(tables) < 2:
        raise ValueError("Do drabinki musi awansować co najmniej 2 zawodników")

    group_of = {pid: g for g, table in enumerate(tables) for pid in table}
    # miejsce w grupie (0 = zwycięzca) -> zawodnicy w kolejności grup
    tiers = [[table[place] for table in tables] for place in range(advance)]
    order = [pid for tier in tiers for pid in tier]

    # zamiany w obrębie jednego miejsca z grup, dopóki zmniejszają liczbę spotkań z tej samej grupy
    # Zaczynamy od najniższych miejsc: zwycięzcy grup (najwyżej rozstawieni, z wolnymi losami)
    # zostają na swoich miejscach, o ile da się to naprawić zamianą słabszych zawodników.
    starts = [sum(len(t) for t in tiers[:k]) for k in range(len(tiers))]
    best = first_round_clashes(order, group_of)
    improved = best > 0
    while improved and best > 0:
        improved = False
        for tier, start in reversed(list(zip(tiers, starts))):
            size = len(tier)
            for i in range(start, start + size):
                for j in range(i + 1, start + size):
                    order[i], order[j] = order[j], order[i]
                    clashes = first_round_clashes(order, group_of)
                    if clashes < best:
                        best, improved = clashes, True
                    else:
                        order[i], order[j] = order[j], order[i]
            if best == 0:
                break
    return order
