from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import Match, SetScore, Stage, Tournament, User
from app.models.enums import MatchStatus, ResultType, StageType, TournamentStatus
from app.schemas.match import MatchRead, ResultIn
from app.services.rating_service import clear_match_rating, has_later_ratings, record_match_rating
from app.services.tournament_service import advance_to_next_stage, next_stage_has_matches
from app.tournament_engine.scoring import evaluate_race_to
from app.tournament_engine.systems.knockout import THIRD_PLACE_POSITION

router = APIRouter(prefix="/matches", tags=["matches"])


def _load_match(db: Session, match_id: int, user: User) -> Match | None:
    """Mecz razem z setami, ale tylko z turnieju tego użytkownika."""
    return db.scalar(
        select(Match)
        .options(selectinload(Match.sets))
        .join(Stage, Match.stage_id == Stage.id)
        .join(Tournament, Stage.tournament_id == Tournament.id)
        .where(Match.id == match_id, Tournament.user_id == user.id)
    )


@router.put("/{match_id}/result", response_model=MatchRead)
def enter_result(
    match_id: int,
    data: ResultIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Zapisuje wynik meczu (sety w małych punktach albo walkower) i przesuwa zwycięzcę dalej."""
    match = _load_match(db, match_id, user)
    if match is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono meczu")

    stage = db.get(Stage, match.stage_id)
    tournament = db.get(Tournament, stage.tournament_id)
    if tournament.status == TournamentStatus.DRAFT:
        raise HTTPException(status.HTTP_409_CONFLICT, "Turniej jeszcze się nie rozpoczął")
    if stage.type not in (StageType.KNOCKOUT, StageType.ROUND_ROBIN):
        raise HTTPException(status.HTTP_409_CONFLICT, "Ten system rozgrywek nie jest jeszcze obsługiwany")
    if match.result_type == ResultType.BYE or match.player1_id is None or match.player2_id is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "W tym meczu nie ma jeszcze obu zawodników")

    if stage.type == StageType.ROUND_ROBIN and next_stage_has_matches(db, tournament, stage):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Drabinka została już utworzona na podstawie tabel grup, nie można zmieniać wyników etapu grupowego",
        )

    # następny mecz zwycięzcy w drabince (brak = to był finał) i mecz o 3. miejsce dla przegranego półfinału
    next_match = None
    third_match = None
    if stage.type == StageType.KNOCKOUT:
        next_match = db.scalar(
            select(Match)
            .options(selectinload(Match.sets))
            .where(
                Match.stage_id == match.stage_id,
                Match.round == match.round + 1,
                Match.position == match.position // 2,
            )
        )
        last_round = db.scalar(select(func.max(Match.round)).where(Match.stage_id == stage.id))
        if match.round == last_round - 1:
            third_match = db.scalar(
                select(Match)
                .options(selectinload(Match.sets))
                .where(
                    Match.stage_id == stage.id,
                    Match.round == last_round,
                    Match.position == THIRD_PLACE_POSITION,
                )
            )
    if match.status == MatchStatus.FINISHED and any(
        m is not None and (m.status == MatchStatus.FINISHED or m.sets) for m in (next_match, third_match)
    ):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Następny mecz zawodników już się rozpoczął, nie można zmienić tego wyniku",
        )

    if match.status == MatchStatus.FINISHED and has_later_ratings(db, match.id):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Któryś z zawodników rozegrał już później inny mecz, nie można zmienić tego wyniku",
        )

    if data.walkover_winner_id is not None:
        if data.walkover_winner_id not in (match.player1_id, match.player2_id):
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_ENTITY,
                "Zwycięzca walkoweru musi być jednym z zawodników meczu",
            )
        winner_id = data.walkover_winner_id
        match.result_type = ResultType.WALKOVER
        match.sets.clear()
        clear_match_rating(db, match.id)  # walkower nie zmienia rankingu
    else:
        try:
            p1_sets, p2_sets, winner = evaluate_race_to(
                [(s.p1, s.p2) for s in data.sets], stage.sets_to_win
            )
        except ValueError as exc:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from exc
        winner_id = match.player1_id if winner == 1 else match.player2_id
        match.result_type = ResultType.NORMAL
        match.sets.clear()
        db.flush()  # usuwa stare sety przed dodaniem nowych (unikalny numer seta w meczu)
        for number, s in enumerate(data.sets, start=1):
            match.sets.append(SetScore(set_number=number, p1_points=s.p1, p2_points=s.p2))
        record_match_rating(db, match, p1_sets, p2_sets, stage.sets_to_win)

    match.winner_id = winner_id
    match.status = MatchStatus.FINISHED

    is_last_stage = stage.position == max(s.position for s in tournament.stages)
    if next_match is not None:
        # zwycięzca zajmuje miejsce w następnym meczu (nadpisuje poprzedniego przy poprawce wyniku)
        if match.position % 2 == 0:
            next_match.player1_id = winner_id
        else:
            next_match.player2_id = winner_id
    if third_match is not None:
        # przegrany półfinału gra o 3. miejsce
        loser_id = match.player2_id if winner_id == match.player1_id else match.player1_id
        if match.position % 2 == 0:
            third_match.player1_id = loser_id
        else:
            third_match.player2_id = loser_id

    # etap kończy się, gdy rozegrano wszystkie jego mecze (w drabince: finał i mecz o 3. miejsce)
    db.flush()
    unfinished = db.scalar(
        select(func.count())
        .select_from(Match)
        .where(Match.stage_id == stage.id, Match.status != MatchStatus.FINISHED)
    )
    if unfinished == 0:
        if is_last_stage:
            tournament.status = TournamentStatus.FINISHED
        else:
            advance_to_next_stage(db, tournament, stage)  # np. po grupach powstaje drabinka

    db.commit()
    return _load_match(db, match_id, user)
