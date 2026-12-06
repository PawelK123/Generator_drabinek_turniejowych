# Importujemy wszystkie modele, żeby Alembic i SQLAlchemy widziały każdą tabelę.
from app.models.match import Match, SetScore
from app.models.player import Player
from app.models.rating import RatingHistory
from app.models.stage import Group, GroupMember, Stage
from app.models.tournament import Tournament, TournamentEntry
from app.models.user import User

__all__ = [
    "User",
    "Player",
    "Tournament",
    "TournamentEntry",
    "Stage",
    "Group",
    "GroupMember",
    "Match",
    "SetScore",
    "RatingHistory",
]
