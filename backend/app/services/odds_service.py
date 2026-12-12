"""Kursy dla meczu: wczytanie historii z bazy, nauka modelu i przewidywanie."""
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Match, RatingHistory, Stage, Tournament
from app.models.enums import MatchStatus, ResultType
from app.prediction.features import HistoricalMatch
from app.prediction.model import (
    MIN_PLAYER_MATCHES,
    PRODUCTION_CONFIG,
    NotEnoughDataError,
    matches_played,
    predict_win_probability,
    train,
)
from app.prediction.odds import MARGIN, match_odds
from app.schemas.odds import OddsRead
from app.services.rating_service import current_ratings


def load_history(
    db: Session, user_id: int, exclude_tournament_id: int | None = None
) -> list[HistoricalMatch]:
    """Zakończone mecze użytkownika zagrane normalnie, od najstarszego do najnowszego.

    Do każdego meczu dołączamy rankingi Elo zawodników sprzed tego meczu. Kolejność ustala
    zapis rankingu (rating_history.id), czyli moment wpisania wyniku, a nie utworzenia meczu.
    Gdy podano exclude_tournament_id, mecze tego turnieju są pomijane (stan "sprzed turnieju").
    """
    query = (
        select(Match)
        .options(selectinload(Match.sets))
        .join(Stage, Match.stage_id == Stage.id)
        .join(Tournament, Stage.tournament_id == Tournament.id)
        .where(
            Tournament.user_id == user_id,
            Match.status == MatchStatus.FINISHED,
            Match.result_type == ResultType.NORMAL,
        )
    )
    if exclude_tournament_id is not None:
        query = query.where(Tournament.id != exclude_tournament_id)
    matches = db.scalars(query).all()
    if not matches:
        return []

    ratings: dict[tuple[int, int], RatingHistory] = {
        (row.match_id, row.player_id): row
        for row in db.scalars(
            select(RatingHistory).where(RatingHistory.match_id.in_([m.id for m in matches]))
        )
    }

    ordered: list[tuple[int, HistoricalMatch]] = []
    for match in matches:
        row1 = ratings.get((match.id, match.player1_id))
        row2 = ratings.get((match.id, match.player2_id))
        if row1 is None or row2 is None or not match.sets or match.winner_id is None:
            continue  # niepełne dane: taki mecz nie nadaje się do nauki
        p1_sets = sum(s.p1_points > s.p2_points for s in match.sets)
        p2_sets = sum(s.p2_points > s.p1_points for s in match.sets)
        ordered.append(
            (
                row1.id,
                HistoricalMatch(
                    player1_id=match.player1_id,
                    player2_id=match.player2_id,
                    winner_id=match.winner_id,
                    p1_sets=p1_sets,
                    p2_sets=p2_sets,
                    rating1_before=row1.rating_before,
                    rating2_before=row2.rating_before,
                ),
            )
        )
    ordered.sort(key=lambda item: item[0])
    return [match for _, match in ordered]


def calculate_match_odds(db: Session, user_id: int, match: Match, sets_to_win: int) -> OddsRead:
    """Szanse i kursy dla meczu (zawodnicy i format pochodzą z turnieju) albo informacja o braku danych."""
    history = load_history(db, user_id)
    played1 = matches_played(history, match.player1_id)
    played2 = matches_played(history, match.player2_id)

    def unavailable() -> OddsRead:
        return OddsRead(
            match_id=match.id,
            sets_to_win=sets_to_win,
            available=False,
            matches_used=min(played1, played2),
            matches_required=MIN_PLAYER_MATCHES,
            p1_matches_used=played1,
            p2_matches_used=played2,
            margin=MARGIN,
        )

    # kursy tylko, gdy obaj zawodnicy mają dość rozegranych meczów
    if min(played1, played2) < MIN_PLAYER_MATCHES:
        return unavailable()
    try:
        model = train(history, PRODUCTION_CONFIG)
    except NotEnoughDataError:
        return unavailable()

    ratings = current_ratings(db, [match.player1_id, match.player2_id])
    p1 = predict_win_probability(
        model,
        match.player1_id,
        match.player2_id,
        ratings[match.player1_id],
        ratings[match.player2_id],
        sets_to_win=sets_to_win,
    )
    odds1, odds2 = match_odds(p1)
    return OddsRead(
        match_id=match.id,
        sets_to_win=sets_to_win,
        available=True,
        matches_used=min(played1, played2),
        matches_required=MIN_PLAYER_MATCHES,
        p1_matches_used=played1,
        p2_matches_used=played2,
        margin=MARGIN,
        p1_win_probability=round(p1, 4),
        p2_win_probability=round(1.0 - p1, 4),
        odds_p1=round(odds1, 2),
        odds_p2=round(odds2, 2),
    )
