"""Klasyfikacja końcowa turnieju: wczytanie danych z bazy i policzenie miejsc (z remisami ex aequo)."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Match, Stage, Tournament
from app.models.enums import ResultType, StageType
from app.schemas.standings import FinalStandingRow
from app.services.rating_service import tournament_elo
from app.services.standings_service import group_tables
from app.tournament_engine.final_standings import (
    KnockoutMatch,
    RankedPlayer,
    group_ranking,
    knockout_ranking,
    with_group_losers,
)


class FinalStandingsError(Exception):
    """Klasyfikacji nie da się policzyć (np. ostatni etap nie jest jeszcze obsługiwany)."""


def final_standings(db: Session, tournament: Tournament) -> list[FinalStandingRow]:
    """Miejsca według ostatniego etapu turnieju. Zakładamy, że turniej jest już zakończony."""
    stage = max(tournament.stages, key=lambda s: s.position)
    seed_of = {e.player_id: e.seed or 0 for e in tournament.entries}

    ranked: list[RankedPlayer]
    if stage.type == StageType.KNOCKOUT:
        matches = db.scalars(select(Match).where(Match.stage_id == stage.id)).all()
        ranked = knockout_ranking(
            [
                KnockoutMatch(
                    round=m.round,
                    player1_id=m.player1_id,
                    player2_id=m.player2_id,
                    winner_id=m.winner_id,
                    is_bye=m.result_type == ResultType.BYE,
                    position=m.position,
                )
                for m in matches
            ],
            seed_of,
        )
        previous = [s for s in tournament.stages if s.position < stage.position]
        if previous and previous[-1].type == StageType.ROUND_ROBIN:
            # grupy, potem puchar: zawodnicy, którzy odpadli w grupie, są klasyfikowani za uczestnikami drabinki
            group_stage = previous[-1]
            qualified = {p for m in matches for p in (m.player1_id, m.player2_id) if p is not None}
            tables = [
                (group.name, table)
                for group, table in group_tables(db, tournament)
                if group.stage_id == group_stage.id
            ]
            ranked = with_group_losers(ranked, tables, qualified, seed_of)
    elif stage.type == StageType.ROUND_ROBIN:
        tables = [
            (group.name, table)
            for group, table in group_tables(db, tournament)
            if group.stage_id == stage.id
        ]
        ranked = group_ranking(tables, seed_of)
    else:
        raise FinalStandingsError("Ten system rozgrywek nie jest jeszcze obsługiwany")

    elo = tournament_elo(db, tournament.id)
    return [
        FinalStandingRow(
            rank=r.rank,
            shared=r.shared,
            player_id=r.player_id,
            note=r.note,
            elo_after=elo[r.player_id][1] if r.player_id in elo else None,
            elo_change=elo[r.player_id][1] - elo[r.player_id][0] if r.player_id in elo else None,
        )
        for r in ranked
    ]
