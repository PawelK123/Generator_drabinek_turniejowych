from pydantic import BaseModel


class OddsRead(BaseModel):
    """Szanse i kursy na konkretny mecz turnieju.

    Gdy available = false, model nie ma jeszcze dość danych (matches_used < matches_required)
    i pola z szansami oraz kursami są puste.
    """

    match_id: int
    sets_to_win: int  # format meczu odczytany z ustawień etapu turnieju
    available: bool
    matches_used: int  # ile zakończonych meczów było w historii
    matches_required: int  # ile trzeba, żeby kursy były dostępne
    margin: float  # marża bukmachera wbudowana w kursy (0.05 = 5%)
    p1_win_probability: float | None = None
    p2_win_probability: float | None = None
    odds_p1: float | None = None
    odds_p2: float | None = None
