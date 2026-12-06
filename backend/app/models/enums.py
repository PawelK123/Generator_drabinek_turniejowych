import enum


class TournamentStatus(str, enum.Enum):
    DRAFT = "draft"
    IN_PROGRESS = "in_progress"
    FINISHED = "finished"


class StageType(str, enum.Enum):
    SWISS = "swiss"
    KNOCKOUT = "knockout"
    ROUND_ROBIN = "round_robin"


class MatchStatus(str, enum.Enum):
    SCHEDULED = "scheduled"
    FINISHED = "finished"


class ResultType(str, enum.Enum):
    NORMAL = "normal"
    WALKOVER = "walkover"
    BYE = "bye"  # wolny los w drabince (bez rozegrania meczu)
