from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator

# Imię i nazwisko: obcinamy spacje z brzegów, 1-100 znaków (tyle ma kolumna w bazie)
PersonName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class _ClubMixin(BaseModel):
    """Klub jest opcjonalny; pusty tekst traktujemy jak brak klubu."""

    club: str | None = None

    @field_validator("club")
    @classmethod
    def _clean_club(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if len(value) > 100:
            raise ValueError("Nazwa klubu może mieć maksymalnie 100 znaków")
        return value or None


class PlayerCreate(_ClubMixin):
    """Dane przyjmowane przy tworzeniu zawodnika."""

    first_name: PersonName
    last_name: PersonName


class PlayerDetail(BaseModel):
    """Zawodnik z aktualnym rankingiem Elo."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    club: str | None
    is_archived: bool
    created_at: datetime
    elo: float
    # zmiana Elo w ostatnim turnieju zawodnika; None, gdy nie rozegrał jeszcze żadnego meczu
    elo_change: float | None = None


class PlayerUpdate(_ClubMixin):
    """Dane przy edycji (PATCH): wysyłasz tylko to, co chcesz zmienić."""

    first_name: PersonName | None = None
    last_name: PersonName | None = None
    is_archived: bool | None = None


class PlayerRead(BaseModel):
    """Dane zwracane przez API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    club: str | None
    is_archived: bool
    created_at: datetime


class PlayerMatchRead(BaseModel):
    """Jeden rozegrany mecz zawodnika, opisany z jego strony."""

    match_id: int
    tournament_id: int
    tournament_name: str
    round: int
    opponent_id: int
    opponent_name: str
    result_type: str  # "normal" albo "walkover"
    won: bool
    sets_won: int | None  # None przy walkoverze (brak setów)
    sets_lost: int | None
    rating_before: float | None  # None przy walkoverze (ranking się nie zmienia)
    rating_after: float | None
