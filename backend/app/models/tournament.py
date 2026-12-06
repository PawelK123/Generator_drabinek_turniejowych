from datetime import datetime

from sqlalchemy import (
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import TournamentStatus


class Tournament(Base):
    __tablename__ = "tournaments"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    sport: Mapped[str] = mapped_column(
        String(50), server_default="table_tennis"
    )
    status: Mapped[TournamentStatus] = mapped_column(
        Enum(TournamentStatus, native_enum=False, length=20),
        default=TournamentStatus.DRAFT,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    user: Mapped["User"] = relationship(back_populates="tournaments")
    entries: Mapped[list["TournamentEntry"]] = relationship(
        back_populates="tournament", cascade="all, delete-orphan"
    )
    stages: Mapped[list["Stage"]] = relationship(
        back_populates="tournament",
        cascade="all, delete-orphan",
        order_by="Stage.position",
    )


class TournamentEntry(Base):
    """Zawodnik zapisany do turnieju (z rozstawieniem)."""

    __tablename__ = "tournament_entries"
    # ten sam zawodnik nie może być zapisany do turnieju dwa razy
    __table_args__ = (
        UniqueConstraint("tournament_id", "player_id", name="uq_entry_tournament_player"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(
        ForeignKey("tournaments.id", ondelete="CASCADE"), index=True
    )
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), index=True)
    seed: Mapped[int | None] = mapped_column(Integer)

    tournament: Mapped["Tournament"] = relationship(back_populates="entries")
    player: Mapped["Player"] = relationship()
