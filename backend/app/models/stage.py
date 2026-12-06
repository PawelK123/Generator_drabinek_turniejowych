from sqlalchemy import CheckConstraint, Enum, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import StageType


class Stage(Base):
    """Etap turnieju, np. 'grupy' i potem 'puchar'."""

    __tablename__ = "stages"
    __table_args__ = (
        UniqueConstraint("tournament_id", "position", name="uq_stage_tournament_position"),
        CheckConstraint(
            "sets_to_win IS NULL OR sets_to_win BETWEEN 2 AND 4",
            name="ck_stage_sets_to_win_range",
        ),
        CheckConstraint(
            "sets_per_match IS NULL OR sets_per_match BETWEEN 2 AND 6",
            name="ck_stage_sets_per_match_range",
        ),
        CheckConstraint(
            "points_per_set IS NULL OR points_per_set BETWEEN 1 AND 10",
            name="ck_stage_points_per_set_range",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(
        ForeignKey("tournaments.id", ondelete="CASCADE"), index=True
    )
    # kolejność etapu w turnieju (1, 2, ...); "order" to słowo zastrzeżone w SQL
    position: Mapped[int] = mapped_column(Integer)
    type: Mapped[StageType] = mapped_column(
        Enum(StageType, native_enum=False, length=20)
    )
    # Format meczów w etapie zależy od systemu:
    #  - pucharowy, grupowy, grupowo-pucharowy: mecz "do N wygranych setów"
    #    (sets_to_win = 2, 3 lub 4), bez remisów; pola szwajcarskie są puste
    #  - szwajcarski: zawsze gra się stałą liczbę setów (sets_per_match = 2-6),
    #    remis jest dozwolony (np. 2:2), a każdy wygrany set daje points_per_set
    #    punktów (1-10); sets_to_win jest puste
    sets_to_win: Mapped[int | None] = mapped_column(Integer)
    sets_per_match: Mapped[int | None] = mapped_column(Integer)
    points_per_set: Mapped[int | None] = mapped_column(Integer)
    # ustawienia etapu, np. {"rounds": 4} albo {"groups": 2, "advance": 2}
    config: Mapped[dict] = mapped_column(JSONB, default=dict)

    tournament: Mapped["Tournament"] = relationship(back_populates="stages")
    groups: Mapped[list["Group"]] = relationship(
        back_populates="stage", cascade="all, delete-orphan"
    )
    matches: Mapped[list["Match"]] = relationship(
        back_populates="stage", cascade="all, delete-orphan"
    )


class Group(Base):
    """Grupa w etapie grupowym. Tabela nazywa się 'groups' (GROUP to słowo SQL)."""

    __tablename__ = "groups"

    id: Mapped[int] = mapped_column(primary_key=True)
    stage_id: Mapped[int] = mapped_column(
        ForeignKey("stages.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(50))

    stage: Mapped["Stage"] = relationship(back_populates="groups")


class GroupMember(Base):
    """Zawodnik przypisany do grupy w etapie grupowym."""

    __tablename__ = "group_members"
    __table_args__ = (
        UniqueConstraint("group_id", "player_id", name="uq_group_member"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(
        ForeignKey("groups.id", ondelete="CASCADE"), index=True
    )
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), index=True)
