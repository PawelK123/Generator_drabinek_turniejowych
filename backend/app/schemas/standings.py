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
