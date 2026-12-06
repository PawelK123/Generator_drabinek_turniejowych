from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import Player, User
from app.schemas.player import (
    PlayerCreate,
    PlayerDetail,
    PlayerMatchRead,
    PlayerRead,
    PlayerUpdate,
)
from app.services.player_history_service import player_match_history
from app.services.rating_service import current_ratings, tournament_rating_changes

router = APIRouter(prefix="/players", tags=["players"])


def _get_own_player(db: Session, user: User, player_id: int) -> Player:
    """Zwraca zawodnika, ale tylko jeśli należy do tego użytkownika (inaczej 404)."""
    player = db.get(Player, player_id)
    if player is None or player.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono zawodnika")
    return player


def _player_detail(player: Player, elo: float, change: float | None) -> PlayerDetail:
    """Zawodnik z rankingiem Elo i jego zmianą w ostatnim turnieju (zaokrąglone do 0,1)."""
    return PlayerDetail.model_validate(
        {
            **PlayerRead.model_validate(player).model_dump(),
            "elo": round(elo, 1),
            "elo_change": None if change is None else round(change, 1),
        }
    )


@router.post("", response_model=PlayerRead, status_code=status.HTTP_201_CREATED)
def create_player(
    data: PlayerCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    player = Player(
        user_id=user.id,
        first_name=data.first_name,
        last_name=data.last_name,
        club=data.club,
    )
    db.add(player)
    db.commit()
    db.refresh(player)
    return player


@router.get("", response_model=list[PlayerDetail])
def list_players(
    search: str | None = None,
    include_archived: bool = False,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = (
        select(Player)
        .where(Player.user_id == user.id)
        .order_by(Player.last_name, Player.first_name)
    )
    # Wpisany tekst dzielimy na słowa; każde słowo musi pasować do imienia,
    # nazwiska lub klubu (bez względu na wielkość liter i kolejność słów).
    for word in (search or "").split():
        pattern = "%" + word.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        query = query.where(
            or_(
                Player.first_name.ilike(pattern, escape="\\"),
                Player.last_name.ilike(pattern, escape="\\"),
                Player.club.ilike(pattern, escape="\\"),
            )
        )
    if not include_archived:
        query = query.where(Player.is_archived.is_(False))
    players = db.scalars(query).all()
    # jedno zapytanie o rankingi wszystkich zawodników z listy (zamiast jednego na osobę)
    ids = [player.id for player in players]
    ratings = current_ratings(db, ids) if players else {}
    changes = tournament_rating_changes(db, ids)
    return [
        _player_detail(player, ratings[player.id], changes.get(player.id)) for player in players
    ]


@router.get("/{player_id}", response_model=PlayerDetail)
def get_player(
    player_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    player = _get_own_player(db, user, player_id)
    elo = current_ratings(db, [player.id])[player.id]
    change = tournament_rating_changes(db, [player.id]).get(player.id)
    return _player_detail(player, elo, change)


@router.get("/{player_id}/matches", response_model=list[PlayerMatchRead])
def list_player_matches(
    player_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Rozegrane mecze zawodnika od najnowszego, ze zmianą rankingu Elo po każdym z nich."""
    return player_match_history(db, _get_own_player(db, user, player_id))


@router.patch("/{player_id}", response_model=PlayerRead)
def update_player(
    player_id: int,
    data: PlayerUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    player = _get_own_player(db, user, player_id)
    # exclude_unset: zmieniamy tylko pola, które faktycznie przyszły w requeście
    for field, value in data.model_dump(exclude_unset=True).items():
        # tylko klub można wyczyścić (null); imię, nazwisko i archiwizacja muszą mieć wartość
        if value is None and field != "club":
            continue
        setattr(player, field, value)
    db.commit()
    db.refresh(player)
    return player
