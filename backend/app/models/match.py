from sqlalchemy import Enum, ForeignKey, Integer, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import MatchStatus, ResultType


class Match(Base):
    __tablename__ = "matches"

    id: Mapped[int] = mapped_column(primary_key=True)
    stage_id: Mapped[int] = mapped_column(
        ForeignKey("stages.id", ondelete="CASCADE"), index=True
    )
    group_id: Mapped[int | None] = mapped_column(
        ForeignKey("groups.id", ondelete="CASCADE")
    )
    round: Mapped[int] = mapped_column(Integer)
    # numer meczu w obrębie rundy (od 0); w drabince zwycięzca meczu (r, p) trafia do (r+1, p // 2)
    position: Mapped[int] = mapped_column(Integer, server_default=text("0"))

    # NULL = miejsce jeszcze nieobsadzone (czeka na zwycięzcę poprzedniej rundy)
    player1_id: Mapped[int | None] = mapped_column(
        ForeignKey("players.id"), index=True
    )
    player2_id: Mapped[int | None] = mapped_column(
        ForeignKey("players.id"), index=True
    )

    status: Mapped[MatchStatus] = mapped_column(
        Enum(MatchStatus, native_enum=False, length=20),
        default=MatchStatus.SCHEDULED,
    )
    result_type: Mapped[ResultType] = mapped_column(
        Enum(ResultType, native_enum=False, length=20),
        default=ResultType.NORMAL,
    )
    # ustawiane wyłącznie przez kod (z setów albo przy walkowerze)
    winner_id: Mapped[int | None] = mapped_column(ForeignKey("players.id"))

    stage: Mapped["Stage"] = relationship(back_populates="matches")
    sets: Mapped[list["SetScore"]] = relationship(
        back_populates="match",
        cascade="all, delete-orphan",
        order_by="SetScore.set_number",
    )


class SetScore(Base):
    """Wynik jednego seta w małych punktach, np. 11:8."""

    __tablename__ = "set_scores"
    __table_args__ = (
        UniqueConstraint("match_id", "set_number", name="uq_set_match_number"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    match_id: Mapped[int] = mapped_column(
        ForeignKey("matches.id", ondelete="CASCADE"), index=True
    )
    set_number: Mapped[int] = mapped_column(Integer)
    p1_points: Mapped[int] = mapped_column(Integer)
    p2_points: Mapped[int] = mapped_column(Integer)

    match: Mapped["Match"] = relationship(back_populates="sets")
