"""Testy jednostkowe schematów Pydantic (walidacja danych wejściowych API).

Nie potrzebują bazy danych ani serwera: sprawdzają tylko, czy dane są
przyjmowane albo odrzucane zgodnie z regułami.
"""
import pytest
from pydantic import ValidationError

from app.models.enums import StageType
from app.schemas.match import MatchRead, ResultIn, SetIn, StartRequest
from app.schemas.player import PlayerCreate, PlayerUpdate
from app.schemas.stage import StageCreate
from app.schemas.tournament import TournamentCreate


def _knockout(**extra):
    return {"type": StageType.KNOCKOUT, "sets_to_win": 3, **extra}


def _match(sets, **extra):
    data = {
        "id": 1,
        "stage_id": 1,
        "group_id": None,
        "round": 1,
        "position": 0,
        "player1_id": 1,
        "player2_id": 2,
        "status": "finished",
        "result_type": "normal",
        "winner_id": 1,
        "sets": sets,
    }
    data.update(extra)
    return MatchRead(**data)


# --- PlayerCreate / PlayerUpdate ------------------------------------------------


class TestPlayer:
    def test_name_whitespace_is_stripped(self):
        player = PlayerCreate(first_name="  Jan ", last_name=" Kowalski  ")
        assert (player.first_name, player.last_name) == ("Jan", "Kowalski")

    def test_club_is_optional(self):
        assert PlayerCreate(first_name="Jan", last_name="Kowalski").club is None

    def test_empty_club_becomes_none(self):
        assert PlayerCreate(first_name="Jan", last_name="Kowalski", club="   ").club is None

    def test_club_whitespace_is_stripped(self):
        player = PlayerCreate(first_name="Jan", last_name="Kowalski", club="  KTS  ")
        assert player.club == "KTS"

    def test_club_over_100_chars_rejected(self):
        with pytest.raises(ValidationError):
            PlayerCreate(first_name="Jan", last_name="Kowalski", club="K" * 101)

    @pytest.mark.parametrize("field", ["first_name", "last_name"])
    @pytest.mark.parametrize("value", ["", "   "])
    def test_blank_name_rejected(self, field, value):
        data = {"first_name": "Jan", "last_name": "Kowalski", field: value}
        with pytest.raises(ValidationError):
            PlayerCreate(**data)

    def test_name_over_100_chars_rejected(self):
        with pytest.raises(ValidationError):
            PlayerCreate(first_name="J" * 101, last_name="Kowalski")

    def test_missing_name_rejected(self):
        with pytest.raises(ValidationError):
            PlayerCreate(first_name="Jan")

    def test_update_allows_empty_body(self):
        update = PlayerUpdate()
        assert update.model_dump(exclude_unset=True) == {}

    def test_update_distinguishes_unset_club_from_null_club(self):
        # PATCH: brak pola = nie zmieniaj, club=None = usuń klub
        assert "club" not in PlayerUpdate(first_name="Jan").model_dump(exclude_unset=True)
        assert PlayerUpdate(club=None).model_dump(exclude_unset=True) == {"club": None}

    def test_update_blank_name_rejected(self):
        with pytest.raises(ValidationError):
            PlayerUpdate(first_name="  ")


# --- StageCreate ----------------------------------------------------------------


class TestStageCreate:
    @pytest.mark.parametrize("stage_type", [StageType.KNOCKOUT, StageType.ROUND_ROBIN])
    @pytest.mark.parametrize("sets_to_win", [2, 3, 4])
    def test_valid_race_to_n(self, stage_type, sets_to_win):
        stage = StageCreate(type=stage_type, sets_to_win=sets_to_win)
        assert stage.sets_to_win == sets_to_win

    @pytest.mark.parametrize("stage_type", [StageType.KNOCKOUT, StageType.ROUND_ROBIN])
    def test_race_to_n_requires_sets_to_win(self, stage_type):
        with pytest.raises(ValidationError):
            StageCreate(type=stage_type)

    @pytest.mark.parametrize("sets_to_win", [0, 1, 5, -1])
    def test_sets_to_win_out_of_range_rejected(self, sets_to_win):
        with pytest.raises(ValidationError):
            StageCreate(type=StageType.KNOCKOUT, sets_to_win=sets_to_win)

    def test_knockout_rejects_swiss_fields(self):
        with pytest.raises(ValidationError):
            StageCreate(type=StageType.KNOCKOUT, sets_to_win=3, sets_per_match=4)

    def test_knockout_rejects_groups(self):
        with pytest.raises(ValidationError):
            StageCreate(type=StageType.KNOCKOUT, sets_to_win=3, groups=2)

    def test_knockout_rejects_advance(self):
        with pytest.raises(ValidationError):
            StageCreate(type=StageType.KNOCKOUT, sets_to_win=3, advance=2)

    def test_round_robin_accepts_groups_and_advance(self):
        stage = StageCreate(
            type=StageType.ROUND_ROBIN, sets_to_win=3, groups=4, advance=2
        )
        assert (stage.groups, stage.advance) == (4, 2)

    def test_round_robin_groups_are_optional(self):
        stage = StageCreate(type=StageType.ROUND_ROBIN, sets_to_win=3)
        assert stage.groups is None

    @pytest.mark.parametrize("groups", [0, 17])
    def test_groups_out_of_range_rejected(self, groups):
        with pytest.raises(ValidationError):
            StageCreate(type=StageType.ROUND_ROBIN, sets_to_win=3, groups=groups)

    def test_round_robin_rejects_swiss_fields(self):
        with pytest.raises(ValidationError):
            StageCreate(type=StageType.ROUND_ROBIN, sets_to_win=3, rounds=5)

    def test_valid_swiss(self):
        stage = StageCreate(
            type=StageType.SWISS, sets_per_match=4, points_per_set=1, rounds=5
        )
        assert (stage.sets_per_match, stage.points_per_set, stage.rounds) == (4, 1, 5)

    @pytest.mark.parametrize("missing", ["sets_per_match", "points_per_set", "rounds"])
    def test_swiss_requires_all_its_fields(self, missing):
        data = {"sets_per_match": 4, "points_per_set": 1, "rounds": 5}
        del data[missing]
        with pytest.raises(ValidationError):
            StageCreate(type=StageType.SWISS, **data)

    def test_swiss_rejects_sets_to_win(self):
        with pytest.raises(ValidationError):
            StageCreate(
                type=StageType.SWISS,
                sets_per_match=4,
                points_per_set=1,
                rounds=5,
                sets_to_win=3,
            )

    def test_swiss_rejects_groups(self):
        with pytest.raises(ValidationError):
            StageCreate(
                type=StageType.SWISS,
                sets_per_match=4,
                points_per_set=1,
                rounds=5,
                groups=2,
            )

    def test_unknown_type_rejected(self):
        with pytest.raises(ValidationError):
            StageCreate(type="liga_mistrzow", sets_to_win=3)


# --- TournamentCreate -----------------------------------------------------------


class TestTournamentCreate:
    def test_valid_single_stage(self):
        tournament = TournamentCreate(name="Puchar Wiosny", stages=[_knockout()])
        assert tournament.name == "Puchar Wiosny"
        assert len(tournament.stages) == 1

    def test_name_is_stripped(self):
        assert TournamentCreate(name="  Liga  ", stages=[_knockout()]).name == "Liga"

    @pytest.mark.parametrize("name", ["", "   "])
    def test_blank_name_rejected(self, name):
        with pytest.raises(ValidationError):
            TournamentCreate(name=name, stages=[_knockout()])

    def test_name_over_200_chars_rejected(self):
        with pytest.raises(ValidationError):
            TournamentCreate(name="T" * 201, stages=[_knockout()])

    def test_stages_are_required(self):
        with pytest.raises(ValidationError):
            TournamentCreate(name="Liga")

    def test_empty_stage_list_rejected(self):
        with pytest.raises(ValidationError):
            TournamentCreate(name="Liga", stages=[])

    def test_five_stages_accepted(self):
        TournamentCreate(name="Liga", stages=[_knockout() for _ in range(5)])

    def test_six_stages_rejected(self):
        with pytest.raises(ValidationError):
            TournamentCreate(name="Liga", stages=[_knockout() for _ in range(6)])

    def test_invalid_stage_rejects_whole_tournament(self):
        bad_stage = {"type": StageType.KNOCKOUT}  # brak sets_to_win
        with pytest.raises(ValidationError):
            TournamentCreate(name="Liga", stages=[_knockout(), bad_stage])


# --- ResultIn / SetIn -----------------------------------------------------------


class TestResultIn:
    def test_sets_only(self):
        result = ResultIn(sets=[{"p1": 11, "p2": 8}, {"p1": 11, "p2": 7}])
        assert len(result.sets) == 2
        assert result.walkover_winner_id is None

    def test_walkover_only(self):
        result = ResultIn(walkover_winner_id=5)
        assert result.walkover_winner_id == 5
        assert result.sets is None

    def test_nothing_rejected(self):
        with pytest.raises(ValidationError):
            ResultIn()

    def test_empty_sets_without_walkover_rejected(self):
        with pytest.raises(ValidationError):
            ResultIn(sets=[])

    def test_sets_and_walkover_together_rejected(self):
        with pytest.raises(ValidationError):
            ResultIn(sets=[{"p1": 11, "p2": 8}], walkover_winner_id=5)

    @pytest.mark.parametrize("winner_id", [0, -1])
    def test_walkover_winner_must_be_positive(self, winner_id):
        # 0 to wartość wstawiana domyślnie przez Swaggera, więc ma być odrzucana
        with pytest.raises(ValidationError):
            ResultIn(walkover_winner_id=winner_id)

    def test_more_than_nine_sets_rejected(self):
        with pytest.raises(ValidationError):
            ResultIn(sets=[{"p1": 11, "p2": 8}] * 10)

    def test_nine_sets_accepted(self):
        assert len(ResultIn(sets=[{"p1": 11, "p2": 8}] * 9).sets) == 9

    @pytest.mark.parametrize("p1,p2", [(-1, 5), (5, -1), (100, 0), (0, 100)])
    def test_set_points_out_of_range_rejected(self, p1, p2):
        with pytest.raises(ValidationError):
            SetIn(p1=p1, p2=p2)

    def test_set_points_bounds_accepted(self):
        SetIn(p1=0, p2=99)


# --- StartRequest ---------------------------------------------------------------


class TestStartRequest:
    def test_default_seeding_is_elo(self):
        assert StartRequest().seeding == "elo"

    @pytest.mark.parametrize("seeding", ["elo", "random", "manual"])
    def test_valid_seeding(self, seeding):
        assert StartRequest(seeding=seeding).seeding == seeding

    def test_unknown_seeding_rejected(self):
        with pytest.raises(ValidationError):
            StartRequest(seeding="alfabetycznie")


# --- MatchRead (pola obliczane) -------------------------------------------------


class TestMatchRead:
    def test_set_counts_for_straight_win(self):
        match = _match(
            [
                {"set_number": 1, "p1_points": 11, "p2_points": 8},
                {"set_number": 2, "p1_points": 11, "p2_points": 7},
                {"set_number": 3, "p1_points": 11, "p2_points": 5},
            ]
        )
        assert (match.p1_sets, match.p2_sets) == (3, 0)

    def test_set_counts_for_close_win(self):
        match = _match(
            [
                {"set_number": 1, "p1_points": 11, "p2_points": 8},
                {"set_number": 2, "p1_points": 5, "p2_points": 11},
                {"set_number": 3, "p1_points": 11, "p2_points": 9},
                {"set_number": 4, "p1_points": 9, "p2_points": 11},
                {"set_number": 5, "p1_points": 12, "p2_points": 10},
            ]
        )
        assert (match.p1_sets, match.p2_sets) == (3, 2)

    def test_set_counts_are_none_without_sets(self):
        match = _match([], status="scheduled", winner_id=None)
        assert match.p1_sets is None
        assert match.p2_sets is None

    def test_computed_fields_are_in_serialized_output(self):
        match = _match([{"set_number": 1, "p1_points": 11, "p2_points": 8}])
        dumped = match.model_dump()
        assert dumped["p1_sets"] == 1
        assert dumped["p2_sets"] == 0

    def test_waiting_slot_allows_none_players(self):
        match = _match([], player1_id=None, player2_id=None, status="scheduled", winner_id=None)
        assert match.player1_id is None and match.player2_id is None


# --- zmiana nazwy turnieju ---

def test_tournament_update_strips_name_and_rejects_empty():
    from pydantic import ValidationError

    from app.schemas.tournament import TournamentUpdate

    assert TournamentUpdate(name="  Liga  ").name == "Liga"
    with pytest.raises(ValidationError):
        TournamentUpdate(name="   ")
    with pytest.raises(ValidationError):
        TournamentUpdate(name="x" * 201)
