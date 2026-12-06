"""Historia rozegranych meczów jednego zawodnika (do profilu i wykresu rankingu)."""
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import Match, Player, RatingHistory, Stage, Tournament
from app.models.enums import MatchStatus
from app.schemas.player import PlayerMatchRead


def player_match_history(db: Session, player: Player) -> list[PlayerMatchRead]:
    """Zakończone mecze zawodnika od najnowszego (turniej, etap, runda, pozycja).

    Pomijamy wolne losy (brak przeciwnika). Walkower jest na liście, ale bez setów i bez
    zmiany rankingu.
    """
    rows = db.execute(
        select(Match, Tournament)
        .options(selectinload(Match.sets))
        .join(Stage, Match.stage_id == Stage.id)
        .join(Tournament, Stage.tournament_id == Tournament.id)
        .where(
            Tournament.user_id == player.user_id,
            Match.status == MatchStatus.FINISHED,
            Match.player1_id.is_not(None),
            Match.player2_id.is_not(None),
            or_(Match.player1_id == player.id, Match.player2_id == player.id),
        )
        .order_by(
            Tournament.created_at, Tournament.id, Stage.position, Match.round, Match.position
        )
    ).all()
    if not rows:
        return []

    opponent_ids = {
        m.player2_id if m.player1_id == player.id else m.player1_id for m, _ in rows
    }
    opponents = {p.id: p for p in db.scalars(select(Player).where(Player.id.in_(opponent_ids)))}
    ratings = {
        r.match_id: r
        for r in db.scalars(
            select(RatingHistory).where(
                RatingHistory.player_id == player.id,
                RatingHistory.match_id.in_([m.id for m, _ in rows]),
            )
        )
    }

    history = []
    for match, tournament in rows:
        is_first = match.player1_id == player.id
        opponent = opponents[match.player2_id if is_first else match.player1_id]
        own = [s.p1_points if is_first else s.p2_points for s in match.sets]
        other = [s.p2_points if is_first else s.p1_points for s in match.sets]
        rating = ratings.get(match.id)
        history.append(
            PlayerMatchRead(
                match_id=match.id,
                tournament_id=tournament.id,
                tournament_name=tournament.name,
                round=match.round,
                opponent_id=opponent.id,
                opponent_name=f"{opponent.first_name} {opponent.last_name}",
                result_type=match.result_type.value,
                won=match.winner_id == player.id,
                sets_won=sum(a > b for a, b in zip(own, other)) if own else None,
                sets_lost=sum(b > a for a, b in zip(own, other)) if own else None,
                rating_before=rating.rating_before if rating else None,
                rating_after=rating.rating_after if rating else None,
            )
        )
    history.reverse()  # rozpatrywaliśmy od najstarszego, a lista ma zaczynać się od najnowszego
    return history
