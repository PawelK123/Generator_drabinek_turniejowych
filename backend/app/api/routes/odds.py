from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import Match, Stage, Tournament, User
from app.models.enums import MatchStatus
from app.schemas.odds import OddsRead
from app.services.odds_service import calculate_match_odds

router = APIRouter(prefix="/matches", tags=["odds"])


@router.get("/{match_id}/odds", response_model=OddsRead)
def get_match_odds(
    match_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Szanse i kursy na mecz, który jeszcze się nie odbył.

    Zawodnicy i format meczu (do ilu wygranych setów) są odczytywane z turnieju. Model uczy się
    na zakończonych meczach użytkownika; gdy któryś z zawodników ma mniej niż 10 rozegranych
    meczów, zwraca available = false razem z liczbą meczów każdego z nich.
    """
    row = db.execute(
        select(Match, Stage)
        .join(Stage, Match.stage_id == Stage.id)
        .join(Tournament, Stage.tournament_id == Tournament.id)
        .where(Match.id == match_id, Tournament.user_id == user.id)
    ).first()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono meczu")
    match, stage = row

    if match.status == MatchStatus.FINISHED:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Mecz jest już rozstrzygnięty, kursy dotyczą tylko meczów przed ich rozegraniem"
        )
    if match.player1_id is None or match.player2_id is None:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Mecz czeka jeszcze na zawodników z poprzedniej rundy"
        )
    if stage.sets_to_win is None:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Kursy są dostępne tylko dla meczów do N wygranych setów"
        )
    return calculate_match_odds(db, user.id, match, stage.sets_to_win)
