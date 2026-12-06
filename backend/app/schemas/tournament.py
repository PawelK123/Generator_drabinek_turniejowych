from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.models.enums import TournamentStatus
from app.schemas.player import PlayerRead
from app.schemas.stage import StageCreate, StageRead

# Nazwa turnieju: obcinamy spacje z brzegów, 1-200 znaków (tyle ma kolumna w bazie)
TournamentName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class TournamentCreate(BaseModel):
    """Dane przy tworzeniu turnieju."""

    name: TournamentName
    # etapy są wymagane: turniej powstaje razem z nimi albo wcale (min. 1, max. 5)
    stages: list[StageCreate] = Field(min_length=1, max_length=5)


class TournamentUpdate(BaseModel):
    """Dane przy edycji turnieju (PATCH). Na razie można zmienić tylko nazwę."""

    name: TournamentName


class TournamentRead(BaseModel):
    """Turniej na liście."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    sport: str
    status: TournamentStatus
    created_at: datetime


class TournamentListItem(TournamentRead):
    """Turniej na liście wraz z etapami (żeby pokazać format bez pobierania szczegółów)."""

    stages: list[StageRead]


class EntryCreate(BaseModel):
    """Zapis zawodnika do turnieju: wskazujemy go przez id (z listy wyszukiwania)."""

    player_id: int


class EntryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    seed: int | None
    player: PlayerRead


class TournamentDetail(TournamentRead):
    """Turniej ze szczegółami: zapisani zawodnicy i etapy."""

    entries: list[EntryRead]
    stages: list[StageRead]
