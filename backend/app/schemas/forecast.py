from pydantic import BaseModel


class ForecastPlayer(BaseModel):
    """Szanse jednego zawodnika na wygranie kolejnych rund turnieju pucharowego."""

    player_id: int
    # element r to szansa na wygranie meczu w rundzie r + 1 (ostatni = wygranie turnieju);
    # wolny los w pierwszej rundzie daje 1,0
    round_win_probabilities: list[float]
    title_probability: float


class ForecastShortage(BaseModel):
    """Zawodnik, który ma za mało rozegranych meczów, żeby liczyć prognozę."""

    player_id: int
    matches_used: int


class TournamentForecast(BaseModel):
    """Prognoza turnieju pucharowego z jego stanu początkowego (sprzed pierwszego meczu).

    Gdy available = false, któryś z zawodników ma mniej niż matches_required meczów
    (lista shortages) i pole players jest puste.
    """

    tournament_id: int
    available: bool
    matches_required: int
    rounds: int = 0  # liczba rund drabinki (bez meczu o 3. miejsce)
    sets_to_win: int | None = None
    players: list[ForecastPlayer] = []  # od największej szansy na tytuł
    shortages: list[ForecastShortage] = []
