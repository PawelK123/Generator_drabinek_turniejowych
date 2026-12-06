from pydantic import BaseModel


class StandingRow(BaseModel):
    """Jeden zawodnik w tabeli grupy."""

    place: int
    player_id: int
    played: int
    wins: int
    losses: int
    points: int  # 2 za wygraną, 1 za porażkę, 0 za porażkę walkowerem
    sets_won: int
    sets_lost: int
    set_diff: int
    small_points_for: int
    small_points_against: int
    small_points_diff: int


class GroupStanding(BaseModel):
    group_id: int
    stage_id: int
    name: str
    rows: list[StandingRow]


class FinalStandingRow(BaseModel):
    """Miejsce zawodnika w klasyfikacji końcowej turnieju."""

    rank: int
    shared: bool  # true: miejsce dzielone z innym zawodnikiem (ex aequo)
    player_id: int
    note: str  # skąd to miejsce: runda, w której odpadł, albo punkty w grupie
    elo_after: float | None = None  # Elo po ostatnim meczu turnieju (brak: nie rozegrał meczu)
    elo_change: float | None = None  # zmiana Elo w tym turnieju
