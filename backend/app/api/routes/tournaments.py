from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import Group, GroupMember, Match, Player, Stage, Tournament, TournamentEntry, User
from app.models.enums import StageType, TournamentStatus
from app.schemas.forecast import TournamentForecast
from app.schemas.match import MatchRead, SeedsUpdate, StartRequest
from app.schemas.stage import GroupRead, StageCreate
from app.schemas.standings import FinalStandingRow, GroupStanding
from app.services.forecast_service import ForecastError, knockout_forecast
from app.services.final_standings_service import FinalStandingsError, final_standings
from app.services.standings_service import group_standings
from app.services.tournament_service import StartError, start_tournament
from app.schemas.tournament import (
    EntryCreate,
    EntryRead,
    TournamentCreate,
    TournamentDetail,
    TournamentListItem,
    TournamentRead,
    TournamentUpdate,
)

router = APIRouter(prefix="/tournaments", tags=["tournaments"])


def _get_own_tournament(db: Session, user: User, tournament_id: int) -> Tournament:
    """Zwraca turniej wraz z zapisanymi zawodnikami, ale tylko własny (inaczej 404)."""
    tournament = db.scalar(
        select(Tournament)
        .options(
            selectinload(Tournament.entries).selectinload(TournamentEntry.player),
            selectinload(Tournament.stages),
        )
        .where(Tournament.id == tournament_id, Tournament.user_id == user.id)
    )
    if tournament is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono turnieju")
    return tournament


def _build_stage(position: int, data: StageCreate) -> Stage:
    """Tworzy obiekt etapu z danych API (bez zapisu do bazy)."""
    # ustawienia specyficzne dla systemu trzymamy w polu config
    config: dict = {}
    if data.type == StageType.SWISS:
        config["rounds"] = data.rounds
    elif data.type == StageType.ROUND_ROBIN:
        config["groups"] = data.groups or 1
        if data.advance is not None:
            config["advance"] = data.advance
    return Stage(
        position=position,
        type=data.type,
        sets_to_win=data.sets_to_win,
        sets_per_match=data.sets_per_match,
        points_per_set=data.points_per_set,
        config=config,
    )


def _require_draft(tournament: Tournament) -> None:
    """Skład turnieju można zmieniać tylko przed jego rozpoczęciem."""
    if tournament.status != TournamentStatus.DRAFT:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Skład i etapy można zmieniać tylko w turnieju, który jeszcze się nie rozpoczął",
        )


@router.post("", response_model=TournamentDetail, status_code=status.HTTP_201_CREATED)
def create_tournament(
    data: TournamentCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    tournament = Tournament(
        user_id=user.id,
        name=data.name,
        stages=[_build_stage(i, stage) for i, stage in enumerate(data.stages, start=1)],
    )
    db.add(tournament)
    db.commit()  # jeden zapis: turniej i etapy powstają razem albo wcale
    return _get_own_tournament(db, user, tournament.id)


@router.get("", response_model=list[TournamentListItem])
def list_tournaments(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = (
        select(Tournament)
        .where(Tournament.user_id == user.id)
        .options(selectinload(Tournament.stages))
        .order_by(Tournament.created_at.desc(), Tournament.id.desc())
    )
    return db.scalars(query).all()


@router.get("/{tournament_id}", response_model=TournamentDetail)
def get_tournament(
    tournament_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return _get_own_tournament(db, user, tournament_id)


@router.patch("/{tournament_id}", response_model=TournamentDetail)
def update_tournament(
    tournament_id: int,
    data: TournamentUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Zmiana nazwy turnieju (możliwa w każdym momencie: nie wpływa na wyniki ani rankingi)."""
    tournament = _get_own_tournament(db, user, tournament_id)
    tournament.name = data.name
    db.commit()
    return _get_own_tournament(db, user, tournament_id)


@router.delete("/{tournament_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_tournament(
    tournament_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Usuwa turniej, który jeszcze się nie rozpoczął (razem z zapisami i etapami).

    Turniej w toku lub zakończony ma mecze i rankingi, więc go nie kasujemy (409).
    """
    tournament = _get_own_tournament(db, user, tournament_id)
    if tournament.status != TournamentStatus.DRAFT:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Można usunąć tylko turniej, który jeszcze się nie rozpoczął",
        )
    db.delete(tournament)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{tournament_id}/entries",
    response_model=EntryRead,
    status_code=status.HTTP_201_CREATED,
)
def add_entry(
    tournament_id: int,
    data: EntryCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    tournament = _get_own_tournament(db, user, tournament_id)
    _require_draft(tournament)

    player = db.get(Player, data.player_id)
    if player is None or player.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono zawodnika")
    if player.is_archived:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Zarchiwizowanego zawodnika nie można zapisać do turnieju"
        )
    if any(entry.player_id == player.id for entry in tournament.entries):
        raise HTTPException(status.HTTP_409_CONFLICT, "Ten zawodnik jest już zapisany do turnieju")

    entry = TournamentEntry(tournament_id=tournament.id, player_id=player.id)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    _ = entry.player  # wczytujemy zawodnika, póki sesja jest otwarta (potrzebny w odpowiedzi)
    return entry


@router.delete(
    "/{tournament_id}/entries/{player_id}", status_code=status.HTTP_204_NO_CONTENT
)
def remove_entry(
    tournament_id: int,
    player_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    tournament = _get_own_tournament(db, user, tournament_id)
    _require_draft(tournament)

    entry = next((e for e in tournament.entries if e.player_id == player_id), None)
    if entry is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ten zawodnik nie jest zapisany do turnieju")
    db.delete(entry)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/{tournament_id}/seeds", response_model=TournamentDetail)
def set_seeds(
    tournament_id: int,
    data: SeedsUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Ręczne rozstawienie: kolejność listy to numery rozstawienia (pierwszy = nr 1)."""
    tournament = _get_own_tournament(db, user, tournament_id)
    _require_draft(tournament)

    entered = {e.player_id for e in tournament.entries}
    if len(data.player_ids) != len(set(data.player_ids)) or set(data.player_ids) != entered:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "Lista musi zawierać każdego zapisanego zawodnika dokładnie raz",
        )
    seed_of = {player_id: seed for seed, player_id in enumerate(data.player_ids, start=1)}
    for entry in tournament.entries:
        entry.seed = seed_of[entry.player_id]
    db.commit()
    return _get_own_tournament(db, user, tournament_id)


@router.post("/{tournament_id}/start", response_model=TournamentDetail)
def start(
    tournament_id: int,
    data: StartRequest = StartRequest(),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Rozstawia zawodników, generuje mecze pierwszego etapu i rozpoczyna turniej."""
    tournament = _get_own_tournament(db, user, tournament_id)
    try:
        start_tournament(db, tournament, data.seeding)
    except StartError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    return _get_own_tournament(db, user, tournament_id)


@router.get("/{tournament_id}/matches", response_model=list[MatchRead])
def list_matches(
    tournament_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    _get_own_tournament(db, user, tournament_id)  # sprawdza, czy turniej jest Twój (inaczej 404)
    query = (
        select(Match)
        .options(selectinload(Match.sets))
        .join(Stage, Match.stage_id == Stage.id)
        .where(Stage.tournament_id == tournament_id)
        .order_by(Stage.position, Match.round, Match.position, Match.id)
    )
    return db.scalars(query).all()


@router.get("/{tournament_id}/groups", response_model=list[GroupRead])
def list_groups(
    tournament_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Grupy turnieju z zawodnikami (kolejność zawodników: od najwyższego rozstawienia)."""
    tournament = _get_own_tournament(db, user, tournament_id)
    seed_of = {e.player_id: e.seed or 0 for e in tournament.entries}
    rows = db.execute(
        select(Group, GroupMember.player_id)
        .join(GroupMember, GroupMember.group_id == Group.id)
        .join(Stage, Group.stage_id == Stage.id)
        .where(Stage.tournament_id == tournament_id)
        .order_by(Stage.position, Group.id)
    ).all()
    groups: dict[int, GroupRead] = {}
    for group, player_id in rows:
        groups.setdefault(
            group.id,
            GroupRead(id=group.id, stage_id=group.stage_id, name=group.name, player_ids=[]),
        ).player_ids.append(player_id)
    for g in groups.values():
        g.player_ids.sort(key=lambda pid: seed_of.get(pid, 0))
    return list(groups.values())


@router.get("/{tournament_id}/standings", response_model=list[GroupStanding])
def get_standings(
    tournament_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Tabele grup: miejsce, punkty (2 za wygraną, 1 za porażkę), sety i małe punkty."""
    tournament = _get_own_tournament(db, user, tournament_id)
    return group_standings(db, tournament)


@router.get("/{tournament_id}/final-standings", response_model=list[FinalStandingRow])
def get_final_standings(
    tournament_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Klasyfikacja końcowa zakończonego turnieju. Miejsca dzielone są oznaczone (ex aequo)."""
    tournament = _get_own_tournament(db, user, tournament_id)
    if tournament.status != TournamentStatus.FINISHED:
        raise HTTPException(status.HTTP_409_CONFLICT, "Turniej jeszcze się nie zakończył")
    try:
        return final_standings(db, tournament)
    except FinalStandingsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc


@router.get("/{tournament_id}/forecast", response_model=TournamentForecast)
def get_forecast(
    tournament_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Szanse zawodników na wygranie kolejnych rund i całego turnieju pucharowego.

    Liczone ze stanu sprzed turnieju modelem z aplikacji (dokładnie, bez losowania). Gdy któryś
    z zawodników ma za mało rozegranych meczów, available = false i lista shortages.
    """
    tournament = _get_own_tournament(db, user, tournament_id)
    try:
        return knockout_forecast(db, user.id, tournament)
    except ForecastError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
