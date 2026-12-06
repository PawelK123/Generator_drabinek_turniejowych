from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import StageType


class StageCreate(BaseModel):
    """Dane przy dodawaniu etapu. Wymagane pola zależą od typu etapu (patrz walidator)."""

    type: StageType

    # pucharowy i grupowy: mecz "do N wygranych setów" (bez remisów)
    sets_to_win: int | None = Field(None, ge=2, le=4)

    # szwajcarski: stała liczba setów, remis dozwolony, punkty za każdy wygrany set
    sets_per_match: int | None = Field(None, ge=2, le=6)
    points_per_set: int | None = Field(None, ge=1, le=10)
    rounds: int | None = Field(None, ge=1, le=20)  # liczba rund szwajcarskiego

    # grupowy: liczba grup (domyślnie 1) i ilu zawodników awansuje z każdej grupy
    # (potrzebne, gdy po grupach jest puchar; bez pucharu zostaje puste)
    groups: int | None = Field(None, ge=1, le=16)
    advance: int | None = Field(None, ge=1, le=16)

    @model_validator(mode="after")
    def _check_format(self):
        swiss_fields = {
            "sets_per_match": self.sets_per_match,
            "points_per_set": self.points_per_set,
            "rounds": self.rounds,
        }
        if self.type == StageType.SWISS:
            missing = [name for name, value in swiss_fields.items() if value is None]
            if missing:
                raise ValueError(f"System szwajcarski wymaga pól: {', '.join(missing)}")
            if self.sets_to_win is not None:
                raise ValueError("System szwajcarski nie używa sets_to_win (gra się stałą liczbę setów)")
            if self.groups is not None or self.advance is not None:
                raise ValueError("Pola groups i advance dotyczą tylko systemu grupowego")
        else:
            if self.sets_to_win is None:
                raise ValueError("Ten system wymaga pola sets_to_win (do ilu wygranych setów)")
            extra = [name for name, value in swiss_fields.items() if value is not None]
            if extra:
                raise ValueError(f"Pola {', '.join(extra)} dotyczą tylko systemu szwajcarskiego")
            if self.type != StageType.ROUND_ROBIN and (
                self.groups is not None or self.advance is not None
            ):
                raise ValueError("Pola groups i advance dotyczą tylko systemu grupowego")
        return self


class GroupRead(BaseModel):
    """Grupa w etapie grupowym wraz z id zawodników (od najwyżej rozstawionego)."""

    id: int
    stage_id: int
    name: str
    player_ids: list[int]


class StageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    position: int
    type: StageType
    sets_to_win: int | None
    sets_per_match: int | None
    points_per_set: int | None
    config: dict
