from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator

from app.models.enums import MatchStatus, ResultType


class SetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    set_number: int
    p1_points: int
    p2_points: int


class MatchRead(BaseModel):
    """Mecz w drabince lub tabeli. Zawodników wskazują id (dane graczy są w turnieju)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    stage_id: int
    group_id: int | None
    round: int
    position: int
    player1_id: int | None  # None = miejsce czeka na zwycięzcę poprzedniej rundy
    player2_id: int | None  # None = miejsce czeka na zwycięzcę albo wolny los
    status: MatchStatus
    result_type: ResultType
    winner_id: int | None
    sets: list[SetRead] = []  # puste dla meczu niezagranego, wolnego losu i walkoweru

    @computed_field
    @property
    def p1_sets(self) -> int | None:
        """Wygrane sety zawodnika 1 (np. 3 w wyniku 3:0); None, gdy nie ma setów."""
        return sum(s.p1_points > s.p2_points for s in self.sets) if self.sets else None

    @computed_field
    @property
    def p2_sets(self) -> int | None:
        return sum(s.p2_points > s.p1_points for s in self.sets) if self.sets else None


class StartRequest(BaseModel):
    """Jak rozstawić zawodników przy starcie turnieju."""

    seeding: Literal["elo", "random", "manual"] = "elo"


class SeedsUpdate(BaseModel):
    """Ręczne rozstawienie: id wszystkich zapisanych zawodników od rozstawienia nr 1."""

    player_ids: list[int]


class SetIn(BaseModel):
    """Jeden set w małych punktach, np. 11:8."""

    p1: int = Field(ge=0, le=99)
    p2: int = Field(ge=0, le=99)


class ResultIn(BaseModel):
    """Wynik meczu: albo lista setów, albo walkower (podajesz zwycięzcę)."""

    model_config = ConfigDict(
        # przykład pokazywany w /docs (bez pola walkower, żeby nie wpisywało się tam 0)
        json_schema_extra={
            "examples": [{"sets": [{"p1": 11, "p2": 8}, {"p1": 11, "p2": 7}, {"p1": 11, "p2": 5}]}]
        }
    )

    sets: list[SetIn] | None = Field(None, max_length=9)
    walkover_winner_id: int | None = Field(None, ge=1)

    @model_validator(mode="after")
    def _exactly_one(self):
        has_sets = bool(self.sets)
        if has_sets == (self.walkover_winner_id is not None):
            raise ValueError("Podaj albo sets, albo walkover_winner_id (dokładnie jedno z nich)")
        return self
