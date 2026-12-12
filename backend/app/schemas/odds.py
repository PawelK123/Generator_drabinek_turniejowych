from pydantic import BaseModel


class OddsRead(BaseModel):
    """Szanse i kursy na konkretny mecz turnieju.

    Gdy available = false, któryś z zawodników ma za mało rozegranych meczów (matches_used <
    matches_required) i pola z szansami oraz kursami są puste.
    """

    match_id: int
    sets_to_win: int  # format meczu odczytany z ustawień etapu turnieju
    available: bool
    matches_used: int  # ile meczów ma słabiej doświadczony z dwóch zawodników
    matches_required: int  # ile meczów musi mieć KAŻDY zawodnik, żeby kursy były dostępne
    p1_matches_used: int = 0  # rozegrane mecze zawodnika 1
    p2_matches_used: int = 0  # rozegrane mecze zawodnika 2
    margin: float  # marża bukmachera wbudowana w kursy (0.05 = 5%)
    p1_win_probability: float | None = None
    p2_win_probability: float | None = None
    odds_p1: float | None = None
    odds_p2: float | None = None
