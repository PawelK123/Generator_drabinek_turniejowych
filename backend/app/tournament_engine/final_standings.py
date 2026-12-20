"""Miejsca końcowe turnieju (czysta logika, bez bazy danych).

Gdy zawodników nie da się rozdzielić, dzielą miejsce (ex aequo): zawodnicy odpadli w tej samej
rundzie drabinki albo mają to samo miejsce w różnych grupach. Kolejne miejsce po remisie
liczymy tak jak w sporcie: po dwóch zawodnikach na 3. miejscu następne jest 5.
"""
from dataclasses import dataclass

from app.tournament_engine.standings import Standing
from app.tournament_engine.systems.knockout import THIRD_PLACE_POSITION


@dataclass
class RankedPlayer:
    player_id: int
    rank: int  # miejsce; kilku zawodników może mieć to samo
    shared: bool  # true: to miejsce dzieli ktoś jeszcze (ex aequo)
    note: str  # skąd to miejsce, np. "Półfinał" albo "Grupa A: 4 pkt"


@dataclass
class KnockoutMatch:
    round: int
    player1_id: int | None
    player2_id: int | None
    winner_id: int | None
    is_bye: bool = False  # wolny los nie jest ani wygraną, ani porażką
    position: int = 0  # w ostatniej rundzie: 0 = finał, 1 = mecz o 3. miejsce


def _round_name(round_: int, last_round: int) -> str:
    from_end = last_round - round_
    if from_end == 0:
        return "Finał"
    if from_end == 1:
        return "Półfinał"
    if from_end == 2:
        return "Ćwierćfinał"
    return f"Runda {round_}"


def _mark_shared(entries: list[tuple[int, int, str]]) -> list[RankedPlayer]:
    """Zamienia (zawodnik, miejsce, opis) w wynik z oznaczeniem miejsc dzielonych."""
    counts: dict[int, int] = {}
    for _, rank, _ in entries:
        counts[rank] = counts.get(rank, 0) + 1
    return [RankedPlayer(pid, rank, counts[rank] > 1, note) for pid, rank, note in entries]


def knockout_ranking(matches: list[KnockoutMatch], seed_of: dict[int, int]) -> list[RankedPlayer]:
    """Miejsca z drabinki: zwycięzca 1., przegrany finału 2., a 3. i 4. rozstrzyga mecz o 3. miejsce.
    Bez niego przegrani półfinałów dzielą 3. miejsce. Dalej: ćwierćfinałów wspólnie 5., następnej
    rundy wspólnie 9. itd. (ex aequo)."""
    played = [m for m in matches if not m.is_bye]
    if not played:
        raise ValueError("Brak rozegranych meczów")
    last_round = max(m.round for m in matches)
    third_place = [m for m in played if m.round == last_round and m.position == THIRD_PLACE_POSITION]
    played = [m for m in played if m not in third_place]  # mecz o 3. miejsce nie wyklucza z turnieju
    finals = [m for m in played if m.round == last_round]
    if len(finals) != 1 or finals[0].winner_id is None:
        raise ValueError("Finał nie został rozegrany")
    champion = finals[0].winner_id

    eliminated: dict[int, int] = {}  # zawodnik -> runda, w której przegrał
    for m in played:
        if m.winner_id is None or m.player1_id is None or m.player2_id is None:
            raise ValueError("Nie wszystkie mecze zostały rozegrane")
        loser = m.player2_id if m.winner_id == m.player1_id else m.player1_id
        eliminated[loser] = m.round

    entries = [(champion, 1, "Zwycięzca")]
    for player_id, round_ in eliminated.items():
        entries.append((player_id, 2 ** (last_round - round_) + 1, _round_name(round_, last_round)))

    if third_place:
        bronze = third_place[0]
        if bronze.winner_id is None or bronze.player1_id is None or bronze.player2_id is None:
            raise ValueError("Mecz o 3. miejsce nie został rozegrany")
        fourth = bronze.player2_id if bronze.winner_id == bronze.player1_id else bronze.player1_id
        overrides = {bronze.winner_id: (3, "Wygrał mecz o 3. miejsce"), fourth: (4, "Przegrał mecz o 3. miejsce")}
        entries = [
            (pid, *overrides[pid]) if pid in overrides else (pid, rank, note) for pid, rank, note in entries
        ]
    entries.sort(key=lambda e: (e[1], seed_of.get(e[0], 0), e[0]))
    return _mark_shared(entries)


def group_ranking(
    groups: list[tuple[str, list[Standing]]], seed_of: dict[int, int]
) -> list[RankedPlayer]:
    """Miejsca z etapu grupowego. W jednej grupie: miejsce z tabeli (remis = ex aequo). W kilku
    grupach zawodnicy z tym samym miejscem w swojej grupie dzielą je (zwycięzcy grup są 1. ex aequo),
    bo grup nie da się uczciwie porównać między sobą."""
    rows: list[tuple[int, str, Standing]] = []
    for name, table in groups:
        rank = 0
        for index, standing in enumerate(table, start=1):
            if not standing.tied_with_previous or rank == 0:
                rank = index
            rows.append((rank, name, standing))

    rows.sort(
        key=lambda r: (r[0], -r[2].points, -r[2].set_diff, -r[2].small_points_diff, seed_of.get(r[2].player_id, 0))
    )
    several = len(groups) > 1
    # miejsce liczone jak w sporcie: dwóch zawodników na 1. miejscu, to następny jest 3.
    local_ranks = [r[0] for r in rows]
    entries = [
        (
            s.player_id,
            1 + sum(1 for other in local_ranks if other < rank),
            f"{name}: {s.points} pkt" if several else f"{s.points} pkt",
        )
        for rank, name, s in rows
    ]
    return _mark_shared(entries)


def with_group_losers(
    knockout: list[RankedPlayer],
    groups: list[tuple[str, list[Standing]]],
    qualified: set[int],
    seed_of: dict[int, int],
) -> list[RankedPlayer]:
    """Dokleja do miejsc z drabinki zawodników, którzy odpadli już w grupach (system grupowo-pucharowy).

    Odpadnięci są klasyfikowani za wszystkimi uczestnikami drabinki, według miejsc w grupach
    (jak w group_ranking: to samo miejsce w różnych grupach daje miejsce dzielone).
    """
    remaining = [(name, [s for s in table if s.player_id not in qualified]) for name, table in groups]
    if not any(table for _, table in remaining):
        return knockout
    offset = len(knockout)
    losers = [
        RankedPlayer(r.player_id, r.rank + offset, r.shared, f"Faza grupowa, {r.note}")
        for r in group_ranking(remaining, seed_of)
    ]
    return knockout + losers
