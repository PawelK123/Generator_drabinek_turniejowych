"""Prognoza turnieju pucharowego: szanse każdego zawodnika na wygranie turnieju.

Prognoza opisuje stan SPRZED turnieju (rankingi Elo i forma z chwili jego rozpoczęcia, model
nauczony tylko na meczach z wcześniejszych turniejów), więc nie zmienia się po wpisywaniu
wyników kolejnych meczów.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Match, RatingHistory, Stage, Tournament
from app.models.enums import StageType
from app.prediction.model import (
    MIN_PLAYER_MATCHES,
    PRODUCTION_CONFIG,
    NotEnoughDataError,
    matches_played,
    pairwise_win_probabilities,
    train,
)
from app.schemas.forecast import ForecastPlayer, ForecastShortage, TournamentForecast
from app.services.odds_service import load_history
from app.services.rating_service import current_ratings
from app.tournament_engine.forecast import knockout_chances


class ForecastError(Exception):
    """Turnieju nie da się prognozować (inny system, brak drabinki)."""


def _starting_ratings(db: Session, tournament_id: int, player_ids: list[int]) -> dict[int, float]:
    """Ranking Elo zawodników sprzed ich pierwszego meczu w tym turnieju."""
    ratings = current_ratings(db, player_ids)  # zawodnik bez meczu w turnieju: ranking bieżący
    rows = db.execute(
        select(RatingHistory.player_id, RatingHistory.rating_before)
        .join(Match, RatingHistory.match_id == Match.id)
        .join(Stage, Match.stage_id == Stage.id)
        .where(Stage.tournament_id == tournament_id, RatingHistory.player_id.in_(player_ids))
        .order_by(RatingHistory.id)
    ).all()
    seen: set[int] = set()
    for player_id, rating_before in rows:
        if player_id not in seen:  # pierwszy wpis = ranking sprzed turnieju
            ratings[player_id] = rating_before
            seen.add(player_id)
    return ratings


def knockout_forecast(db: Session, user_id: int, tournament: Tournament) -> TournamentForecast:
    stage = tournament.stages[0] if tournament.stages else None
    if stage is None or stage.type != StageType.KNOCKOUT:
        raise ForecastError("Prognoza jest na razie dostępna tylko dla turniejów pucharowych")
    first_round = db.scalars(
        select(Match).where(Match.stage_id == stage.id, Match.round == 1).order_by(Match.position)
    ).all()
    if not first_round:
        raise ForecastError("Turniej jeszcze się nie rozpoczął, więc nie ma drabinki")
    if stage.sets_to_win is None:
        raise ForecastError("Prognoza wymaga meczów do N wygranych setów")

    bracket = [(m.player1_id, m.player2_id) for m in first_round]
    player_ids = sorted({p for pair in bracket for p in pair if p is not None})

    history = load_history(db, user_id, exclude_tournament_id=tournament.id)
    shortages = [
        ForecastShortage(player_id=pid, matches_used=matches_played(history, pid))
        for pid in player_ids
        if matches_played(history, pid) < MIN_PLAYER_MATCHES
    ]

    def unavailable() -> TournamentForecast:
        return TournamentForecast(
            tournament_id=tournament.id,
            available=False,
            matches_required=MIN_PLAYER_MATCHES,
            sets_to_win=stage.sets_to_win,
            shortages=shortages,
        )

    if shortages:
        return unavailable()
    try:
        model = train(history, PRODUCTION_CONFIG)
    except NotEnoughDataError:
        return unavailable()

    ratings = _starting_ratings(db, tournament.id, player_ids)
    probabilities = pairwise_win_probabilities(model, ratings, stage.sets_to_win)
    chances = knockout_chances(bracket, lambda a, b: probabilities[(a, b)])

    players = [
        ForecastPlayer(
            player_id=pid,
            round_win_probabilities=[round(p, 4) for p in values],
            title_probability=round(values[-1], 4),
        )
        for pid, values in chances.items()
    ]
    players.sort(key=lambda player: -player.title_probability)
    return TournamentForecast(
        tournament_id=tournament.id,
        available=True,
        matches_required=MIN_PLAYER_MATCHES,
        rounds=len(next(iter(chances.values()))),
        sets_to_win=stage.sets_to_win,
        players=players,
    )
