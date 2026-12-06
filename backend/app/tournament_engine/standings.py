"""Tabela grupy: punkty i kolejność (czysta logika, bez bazy danych).

Punkty za mecz: 2 za wygraną, 1 za porażkę, 0 za porażkę walkowerem.
Kolejność: punkty, potem bezpośredni mecz (tylko gdy dokładnie dwóch zawodników ma tyle samo
punktów), potem różnica setów, różnica małych punktów i na końcu rozstawienie.
Walkower nie wnosi setów ani małych punktów do statystyk.
"""
from dataclasses import dataclass

WIN_POINTS = 2
LOSS_POINTS = 1
WALKOVER_LOSS_POINTS = 0


@dataclass
class MatchResult:
    """Zakończony mecz: kto z kim, kto wygrał i sety w małych punktach (z punktu widzenia zawodnika 1)."""

    player1_id: int
    player2_id: int
    winner_id: int
    sets: list[tuple[int, int]]
    walkover: bool = False


@dataclass
class Standing:
    player_id: int
    place: int = 0
    played: int = 0
    wins: int = 0
    losses: int = 0
    points: int = 0
    sets_won: int = 0
    sets_lost: int = 0
    small_points_for: int = 0
    small_points_against: int = 0
    # true: nic nie rozstrzygnęło kolejności względem poprzednika w tabeli (rozdzieliło go tylko
    # rozstawienie), więc to miejsce zawodnicy dzielą (ex aequo)
    tied_with_previous: bool = False

    @property
    def set_diff(self) -> int:
        return self.sets_won - self.sets_lost

    @property
    def small_points_diff(self) -> int:
        return self.small_points_for - self.small_points_against


def _break_tie(tied: list[Standing], head_to_head: dict[frozenset, int], seed_index: dict[int, int]) -> list[Standing]:
    if len(tied) == 2:
        a, b = tied
        winner_id = head_to_head.get(frozenset((a.player_id, b.player_id)))
        if winner_id is not None:
            return [a, b] if winner_id == a.player_id else [b, a]
    ordered = sorted(
        tied,
        key=lambda s: (-s.set_diff, -s.small_points_diff, seed_index[s.player_id]),
    )
    for previous, current in zip(ordered, ordered[1:]):
        current.tied_with_previous = (
            previous.set_diff == current.set_diff
            and previous.small_points_diff == current.small_points_diff
        )
    return ordered


def compute_standings(player_ids: list[int], results: list[MatchResult]) -> list[Standing]:
    """Tabela dla zawodników podanych od najwyższego rozstawienia i zakończonych meczów."""
    stats = {pid: Standing(pid) for pid in player_ids}
    seed_index = {pid: i for i, pid in enumerate(player_ids)}
    head_to_head: dict[frozenset, int] = {}

    for r in results:
        p1, p2 = stats[r.player1_id], stats[r.player2_id]
        winner = stats[r.winner_id]
        loser = p2 if winner is p1 else p1
        winner.played += 1
        loser.played += 1
        winner.wins += 1
        loser.losses += 1
        winner.points += WIN_POINTS
        loser.points += WALKOVER_LOSS_POINTS if r.walkover else LOSS_POINTS
        if not r.walkover:
            for a, b in r.sets:
                p1.small_points_for += a
                p1.small_points_against += b
                p2.small_points_for += b
                p2.small_points_against += a
                if a > b:
                    p1.sets_won += 1
                    p2.sets_lost += 1
                else:
                    p2.sets_won += 1
                    p1.sets_lost += 1
        head_to_head[frozenset((r.player1_id, r.player2_id))] = r.winner_id

    by_points = sorted(stats.values(), key=lambda s: (-s.points, seed_index[s.player_id]))
    ordered: list[Standing] = []
    i = 0
    while i < len(by_points):
        j = i
        while j < len(by_points) and by_points[j].points == by_points[i].points:
            j += 1
        ordered.extend(_break_tie(by_points[i:j], head_to_head, seed_index))
        i = j

    for place, standing in enumerate(ordered, start=1):
        standing.place = place
    return ordered
