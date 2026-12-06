"""Logika startu turnieju: rozstawienie zawodników i wygenerowanie meczów."""
from sqlalchemy.orm import Session

from app.models import Group, GroupMember, Match, Stage, Tournament
from app.models.enums import MatchStatus, ResultType, StageType, TournamentStatus
from app.services.rating_service import current_ratings
from app.tournament_engine.seeding.seeding import SeedingMode, order_players
from app.tournament_engine.systems.knockout import build_knockout
from app.tournament_engine.systems.round_robin import build_round_robin, snake_groups


class StartError(Exception):
    """Turnieju nie da się rozpocząć (komunikat jest pokazywany użytkownikowi)."""


def _create_knockout_matches(db: Session, stage: Stage, ordered: list[int]) -> None:
    for spec in build_knockout(ordered):
        match = Match(
            stage_id=stage.id,
            round=spec.round,
            position=spec.position,
            player1_id=spec.player1_id,
            player2_id=spec.player2_id,
        )
        if spec.is_bye:  # wolny los: mecz od razu zakończony, zawodnik awansuje
            match.status = MatchStatus.FINISHED
            match.result_type = ResultType.BYE
            match.winner_id = spec.player1_id
        db.add(match)


def _create_group_matches(db: Session, stage: Stage, ordered: list[int]) -> None:
    n_groups = (stage.config or {}).get("groups", 1)
    groups = snake_groups(ordered, n_groups)

    group_rows = []
    for index, members in enumerate(groups):
        group = Group(stage_id=stage.id, name=f"Grupa {chr(ord('A') + index)}")
        db.add(group)
        group_rows.append(group)
        db.flush()  # potrzebujemy id grupy
        for player_id in members:
            db.add(GroupMember(group_id=group.id, player_id=player_id))

    for spec in build_round_robin(groups):
        db.add(
            Match(
                stage_id=stage.id,
                group_id=group_rows[spec.group_index].id,
                round=spec.round,
                position=spec.position,
                player1_id=spec.player1_id,
                player2_id=spec.player2_id,
            )
        )


def start_tournament(db: Session, tournament: Tournament, mode: SeedingMode) -> None:
    """Rozstawia zawodników, generuje mecze etapu i zmienia status na 'w toku'."""
    if tournament.status != TournamentStatus.DRAFT:
        raise StartError("Turniej już się rozpoczął")

    entries = tournament.entries
    if len(entries) < 2:
        raise StartError("Do rozpoczęcia turnieju potrzeba co najmniej 2 zawodników")

    if not tournament.stages:  # turnieje sprzed wprowadzenia obowiązkowych etapów
        raise StartError("Turniej nie ma żadnego etapu")
    if len(tournament.stages) > 1:
        raise StartError("Turnieje wieloetapowe (np. grupy + puchar) nie są jeszcze obsługiwane")
    stage = tournament.stages[0]
    if stage.type not in (StageType.KNOCKOUT, StageType.ROUND_ROBIN):
        raise StartError("Ten system rozgrywek nie jest jeszcze obsługiwany")

    player_ids = [e.player_id for e in entries]
    try:
        ordered = order_players(
            player_ids,
            mode,
            ratings=current_ratings(db, player_ids) if mode == "elo" else None,
            manual_seeds={e.player_id: e.seed for e in entries if e.seed is not None},
        )
    except ValueError as exc:
        raise StartError(str(exc)) from exc

    seed_of = {player_id: seed for seed, player_id in enumerate(ordered, start=1)}
    for entry in entries:
        entry.seed = seed_of[entry.player_id]

    try:
        if stage.type == StageType.KNOCKOUT:
            _create_knockout_matches(db, stage, ordered)
        else:
            _create_group_matches(db, stage, ordered)
    except ValueError as exc:
        raise StartError(str(exc)) from exc

    tournament.status = TournamentStatus.IN_PROGRESS
    db.commit()
