"""Zapis rankingu Elo po meczu (korzysta z czystej logiki w tournament_engine.rating)."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Match, RatingHistory, Stage
from app.tournament_engine.rating import (
    DEFAULT_ELO,
    margin_multiplier,
    update_ratings,
)


def current_ratings(db: Session, player_ids: list[int]) -> dict[int, float]:
    """Ostatni znany ranking Elo każdego zawodnika (bez meczów: wartość domyślna)."""
    ratings = {pid: DEFAULT_ELO for pid in player_ids}
    rows = db.execute(
        select(RatingHistory.player_id, RatingHistory.rating_after)
        .where(RatingHistory.player_id.in_(player_ids))
        .order_by(RatingHistory.id)
    ).all()
    for player_id, rating_after in rows:  # późniejsze wpisy nadpisują wcześniejsze
        ratings[player_id] = rating_after
    return ratings


def latest_tournament_change(rows: list[tuple[int, int, int, float, float]]) -> dict[int, float]:
    """Zmiana Elo każdego zawodnika w jego ostatnim turnieju (czysta logika, bez bazy).

    Wiersze: (id wpisu, id zawodnika, id turnieju, ranking przed, ranking po). Ostatni turniej
    zawodnika to turniej jego najnowszego wpisu; zmiana to ranking po ostatnim meczu w tym
    turnieju minus ranking przed pierwszym meczem w nim.
    """
    ordered = sorted(rows, key=lambda row: row[0])
    latest_tournament = {player_id: tournament_id for _, player_id, tournament_id, _, _ in ordered}
    first_before: dict[int, float] = {}
    last_after: dict[int, float] = {}
    for _, player_id, tournament_id, before, after in ordered:
        if tournament_id != latest_tournament[player_id]:
            continue
        first_before.setdefault(player_id, before)
        last_after[player_id] = after
    return {pid: last_after[pid] - first_before[pid] for pid in first_before}


def tournament_rating_changes(db: Session, player_ids: list[int]) -> dict[int, float]:
    """Zmiana Elo w ostatnim turnieju dla każdego zawodnika, który rozegrał jakiś mecz."""
    if not player_ids:
        return {}
    rows = db.execute(
        select(
            RatingHistory.id,
            RatingHistory.player_id,
            Stage.tournament_id,
            RatingHistory.rating_before,
            RatingHistory.rating_after,
        )
        .join(Match, RatingHistory.match_id == Match.id)
        .join(Stage, Match.stage_id == Stage.id)
        .where(RatingHistory.player_id.in_(player_ids))
    ).all()
    return latest_tournament_change([tuple(row) for row in rows])


def has_later_ratings(db: Session, match_id: int) -> bool:
    """Czy któryś z zawodników ma ranking policzony po tym meczu (wtedy nie wolno go poprawiać)."""
    rows = db.scalars(select(RatingHistory).where(RatingHistory.match_id == match_id)).all()
    for row in rows:
        later = db.scalar(
            select(RatingHistory.id)
            .where(RatingHistory.player_id == row.player_id, RatingHistory.id > row.id)
            .limit(1)
        )
        if later is not None:
            return True
    return False


def clear_match_rating(db: Session, match_id: int) -> None:
    """Usuwa ranking policzony dla meczu (np. gdy wynik zmieniono na walkower)."""
    for row in db.scalars(select(RatingHistory).where(RatingHistory.match_id == match_id)).all():
        db.delete(row)
    db.flush()


def record_match_rating(
    db: Session, match: Match, p1_sets: int, p2_sets: int, sets_to_win: int
) -> None:
    """Liczy nowe rankingi obu zawodników po meczu i zapisuje je w historii (przed i po).

    Przy poprawce wyniku zaczynamy od tych samych rankingów "przed" co w pierwszym zapisie.
    """
    old = {
        row.player_id: row.rating_before
        for row in db.scalars(select(RatingHistory).where(RatingHistory.match_id == match.id))
    }
    if old:
        before = old
        clear_match_rating(db, match.id)
    else:
        before = current_ratings(db, [match.player1_id, match.player2_id])

    score1 = 1.0 if p1_sets > p2_sets else 0.0 if p1_sets < p2_sets else 0.5
    multiplier = margin_multiplier(abs(p1_sets - p2_sets), sets_to_win)
    after1, after2 = update_ratings(
        before[match.player1_id], before[match.player2_id], score1, multiplier
    )
    db.add(RatingHistory(player_id=match.player1_id, match_id=match.id,
                         rating_before=before[match.player1_id], rating_after=after1))
    db.add(RatingHistory(player_id=match.player2_id, match_id=match.id,
                         rating_before=before[match.player2_id], rating_after=after2))


def elo_in_tournament(rows: list[tuple[int, int, float, float]]) -> dict[int, tuple[float, float]]:
    """Elo każdego zawodnika przed pierwszym i po ostatnim meczu turnieju (czysta logika, bez bazy).

    Wiersze: (id wpisu, id zawodnika, ranking przed, ranking po). Zawodnik bez rozegranego
    meczu (np. same walkowery) nie ma wpisu.
    """
    first_before: dict[int, float] = {}
    last_after: dict[int, float] = {}
    for _, player_id, before, after in sorted(rows, key=lambda row: row[0]):
        first_before.setdefault(player_id, before)
        last_after[player_id] = after
    return {pid: (first_before[pid], last_after[pid]) for pid in first_before}


def tournament_elo(db: Session, tournament_id: int) -> dict[int, tuple[float, float]]:
    """Elo zawodników przed turniejem i po nim, na podstawie historii rankingu."""
    rows = db.execute(
        select(
            RatingHistory.id,
            RatingHistory.player_id,
            RatingHistory.rating_before,
            RatingHistory.rating_after,
        )
        .join(Match, RatingHistory.match_id == Match.id)
        .join(Stage, Match.stage_id == Stage.id)
        .where(Stage.tournament_id == tournament_id)
    ).all()
    return elo_in_tournament([tuple(row) for row in rows])
