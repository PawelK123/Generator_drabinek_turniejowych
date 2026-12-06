"""Tabele grup turnieju (korzysta z czystej logiki w tournament_engine.standings)."""
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Group, GroupMember, Match, Stage, Tournament
from app.models.enums import MatchStatus, ResultType
from app.schemas.standings import GroupStanding, StandingRow
from app.tournament_engine.standings import MatchResult, Standing, compute_standings


def group_tables(db: Session, tournament: Tournament) -> list[tuple[Group, list[Standing]]]:
    """Tabela każdej grupy turnieju (puste, jeśli turniej nie ma etapu grupowego albo się nie rozpoczął)."""
    seed_of = {e.player_id: e.seed or 0 for e in tournament.entries}

    members: dict[int, list[int]] = {}
    groups: dict[int, Group] = {}
    rows = db.execute(
        select(Group, GroupMember.player_id)
        .join(GroupMember, GroupMember.group_id == Group.id)
        .join(Stage, Group.stage_id == Stage.id)
        .where(Stage.tournament_id == tournament.id)
        .order_by(Stage.position, Group.id)
    ).all()
    for group, player_id in rows:
        groups[group.id] = group
        members.setdefault(group.id, []).append(player_id)

    matches = db.scalars(
        select(Match)
        .options(selectinload(Match.sets))
        .where(
            Match.group_id.in_(list(groups)),
            Match.status == MatchStatus.FINISHED,
            Match.winner_id.is_not(None),
        )
    ).all() if groups else []

    results_by_group: dict[int, list[MatchResult]] = {gid: [] for gid in groups}
    for m in matches:
        results_by_group[m.group_id].append(
            MatchResult(
                player1_id=m.player1_id,
                player2_id=m.player2_id,
                winner_id=m.winner_id,
                sets=[(s.p1_points, s.p2_points) for s in m.sets],
                walkover=m.result_type == ResultType.WALKOVER,
            )
        )

    tables = []
    for gid, group in groups.items():
        ids = sorted(members[gid], key=lambda pid: seed_of.get(pid, 0))
        tables.append((group, compute_standings(ids, results_by_group[gid])))
    return tables


def group_standings(db: Session, tournament: Tournament) -> list[GroupStanding]:
    """Tabele grup w postaci odpowiedzi API."""
    standings = []
    for group, table in group_tables(db, tournament):
        gid = group.id
        standings.append(
            GroupStanding(
                group_id=gid,
                stage_id=group.stage_id,
                name=group.name,
                rows=[
                    StandingRow(
                        place=s.place, player_id=s.player_id, played=s.played, wins=s.wins,
                        losses=s.losses, points=s.points, sets_won=s.sets_won, sets_lost=s.sets_lost,
                        set_diff=s.set_diff, small_points_for=s.small_points_for,
                        small_points_against=s.small_points_against,
                        small_points_diff=s.small_points_diff,
                    )
                    for s in table
                ],
            )
        )
    return standings
