"""Logika startu turnieju: rozstawienie zawodników i wygenerowanie meczów."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Group, GroupMember, Match, Stage, Tournament
from app.models.enums import MatchStatus, ResultType, StageType, TournamentStatus
from app.services.rating_service import current_ratings
from app.services.standings_service import group_tables
from app.tournament_engine.seeding.seeding import SeedingMode, order_players
from app.tournament_engine.systems.group_knockout import advancing_seed_order
from app.tournament_engine.systems.knockout import build_knockout
from app.tournament_engine.systems.round_robin import build_round_robin, snake_groups


class StartError(Exception):
    """Turnieju nie da się rozpocząć (komunikat jest pokazywany użytkownikowi)."""


def create_knockout_matches(db: Session, stage: Stage, ordered: list[int]) -> None:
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


def _check_group_knockout(stages: list[Stage], players: int) -> None:
    """Jedyny obsługiwany układ wieloetapowy: grupy, a po nich puchar (system grupowo-pucharowy)."""
    group_stage, *rest = stages
    if len(rest) != 1 or group_stage.type != StageType.ROUND_ROBIN or rest[0].type != StageType.KNOCKOUT:
        raise StartError("Wieloetapowe turnieje są obsługiwane tylko w układzie: grupy, potem puchar")
    config = group_stage.config or {}
    advance = config.get("advance")
    if not advance:
        raise StartError("Etap grupowy przed pucharem wymaga liczby zawodników awansujących z grupy")
    groups = config.get("groups", 1)
    smallest_group = players // groups
    if advance > smallest_group:
        raise StartError(
            f"Z każdej grupy ma awansować {advance} zawodników, a najmniejsza grupa będzie miała ich "
            f"tylko {smallest_group}. Zmniejsz liczbę awansujących albo liczbę grup."
        )
    if advance * groups < 2:
        raise StartError("Do drabinki musi awansować co najmniej 2 zawodników")


def next_stage_has_matches(db: Session, tournament: Tournament, stage: Stage) -> bool:
    """Czy mecze etapu po podanym już istnieją (np. drabinka po grupach)."""
    later = [s.id for s in tournament.stages if s.position > stage.position]
    if not later:
        return False
    count = db.scalar(select(func.count()).select_from(Match).where(Match.stage_id.in_(later)))
    return bool(count)


def advance_to_next_stage(db: Session, tournament: Tournament, finished_stage: Stage) -> None:
    """Po rozegraniu wszystkich meczów etapu grupowego tworzy drabinkę kolejnego etapu pucharowego.

    Z każdej grupy awansują najlepsi według tabeli (z tą samą kolejnością, którą widzi użytkownik),
    a do drabinki trafiają jako rozstawieni wg miejsca w grupie (patrz advancing_seed_order).
    """
    if finished_stage.type != StageType.ROUND_ROBIN:
        return
    next_stage = next(
        (s for s in sorted(tournament.stages, key=lambda s: s.position) if s.position > finished_stage.position),
        None,
    )
    if next_stage is None or next_stage.type != StageType.KNOCKOUT:
        return
    if next_stage_has_matches(db, tournament, finished_stage):
        return
    advance = (finished_stage.config or {}).get("advance")
    if not advance:
        return
    tables = [
        [standing.player_id for standing in table]
        for group, table in group_tables(db, tournament)
        if group.stage_id == finished_stage.id
    ]
    create_knockout_matches(db, next_stage, advancing_seed_order(tables, advance))


def start_tournament(db: Session, tournament: Tournament, mode: SeedingMode) -> None:
    """Rozstawia zawodników, generuje mecze etapu i zmienia status na 'w toku'."""
    if tournament.status != TournamentStatus.DRAFT:
        raise StartError("Turniej już się rozpoczął")

    entries = tournament.entries
    if len(entries) < 2:
        raise StartError("Do rozpoczęcia turnieju potrzeba co najmniej 2 zawodników")

    if not tournament.stages:  # turnieje sprzed wprowadzenia obowiązkowych etapów
        raise StartError("Turniej nie ma żadnego etapu")
    stages = sorted(tournament.stages, key=lambda s: s.position)
    stage = stages[0]
    if stage.type not in (StageType.KNOCKOUT, StageType.ROUND_ROBIN):
        raise StartError("Ten system rozgrywek nie jest jeszcze obsługiwany")
    if len(stages) > 1:
        _check_group_knockout(stages, len(entries))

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
            create_knockout_matches(db, stage, ordered)
        else:
            _create_group_matches(db, stage, ordered)
    except ValueError as exc:
        raise StartError(str(exc)) from exc

    tournament.status = TournamentStatus.IN_PROGRESS
    db.commit()
