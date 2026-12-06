from sqlalchemy import Float, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class RatingHistory(Base):
    """Ranking Elo zawodnika przed i po meczu (do trenowania modelu bez 'podglądania przyszłości')."""

    __tablename__ = "rating_history"
    __table_args__ = (
        UniqueConstraint("player_id", "match_id", name="uq_rating_player_match"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"), index=True)
    match_id: Mapped[int] = mapped_column(
        ForeignKey("matches.id", ondelete="CASCADE"), index=True
    )
    rating_before: Mapped[float] = mapped_column(Float)
    rating_after: Mapped[float] = mapped_column(Float)
