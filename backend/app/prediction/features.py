"""Cechy do przewidywania wyniku meczu z historii pojedynków (czysta logika, bez bazy danych).

Dla każdego zakończonego meczu budujemy wiersz uczący:
  cechy = stan zawodników *przed* tym meczem (żeby model nie widział wyniku, który ma przewidzieć),
  cel   = jaka część setów przypadła zawodnikowi 1 (przycięta do 0,05 ... 0,95).

Cechy to różnice (zawodnik 1 minus zawodnik 2):
  1. ranking Elo (w jednostkach po 400 punktów, żeby skala była podobna do pozostałych cech),
  2. odsetek wygranych meczów,
  3. forma, czyli odsetek wygranych w ostatnich FORM_WINDOW meczach.
Zawodnik bez historii ma w cechach 2 i 3 wartość neutralną (0,5).
"""
from collections import deque
from dataclasses import dataclass, field

from app.prediction.odds import clip_probability

FORM_WINDOW = 10
ELO_SCALE = 400.0
NEUTRAL = 0.5

FEATURE_NAMES = ("elo_diff", "win_rate_diff", "form_diff")

__all__ = [
    "ELO_SCALE",
    "FEATURE_NAMES",
    "FORM_WINDOW",
    "HistoricalMatch",
    "PlayerForm",
    "TrainingRow",
    "feature_vector",
    "replay_history",
    "set_share",
    "with_mirrored",
]


@dataclass
class HistoricalMatch:
    """Zakończony mecz zagrany normalnie (bez walkowera i wolnego losu), z rankingami sprzed meczu."""

    player1_id: int
    player2_id: int
    winner_id: int
    p1_sets: int
    p2_sets: int
    rating1_before: float
    rating2_before: float


@dataclass
class PlayerForm:
    """Dotychczasowe wyniki jednego zawodnika.

    prior to liczba "wirtualnych" meczów rozegranych na 50%, doliczanych do statystyk
    (wygładzanie). Przy małej historii przybliża wartości do 0,5, więc jeden mecz nie
    robi z nich skrajności. Domyślnie 0 (bez wygładzania).
    """

    played: int = 0
    wins: int = 0
    recent: deque = field(default_factory=lambda: deque(maxlen=FORM_WINDOW))
    prior: float = 0.0

    @property
    def win_rate(self) -> float:
        total = self.played + self.prior
        return (self.wins + NEUTRAL * self.prior) / total if total else NEUTRAL

    @property
    def recent_form(self) -> float:
        total = len(self.recent) + self.prior
        return (sum(self.recent) + NEUTRAL * self.prior) / total if total else NEUTRAL

    def record(self, won: bool) -> None:
        self.played += 1
        self.wins += int(won)
        self.recent.append(int(won))


@dataclass
class TrainingRow:
    features: list[float]
    target: float


def set_share(p1_sets: int, p2_sets: int) -> float:
    """Jaka część setów wygrał zawodnik 1, przycięta do 0,05 ... 0,95 (3:0 daje 0,95)."""
    total = p1_sets + p2_sets
    if total <= 0:
        raise ValueError("Mecz bez setów nie nadaje się do nauki")
    return clip_probability(p1_sets / total)


def feature_vector(
    rating1: float, rating2: float, form1: PlayerForm, form2: PlayerForm
) -> list[float]:
    """Cechy meczu zawodnika 1 z zawodnikiem 2 (kolejność jak w FEATURE_NAMES)."""
    return [
        (rating1 - rating2) / ELO_SCALE,
        form1.win_rate - form2.win_rate,
        form1.recent_form - form2.recent_form,
    ]


def replay_history(
    history: list[HistoricalMatch], smoothing: float = 0.0
) -> tuple[list[TrainingRow], dict[int, PlayerForm]]:
    """Odtwarza historię po kolei (od najstarszego meczu).

    Zwraca wiersze uczące oraz aktualną formę każdego zawodnika, potrzebną do
    przewidywania kolejnych, jeszcze niezagranych meczów. smoothing to liczba
    "wirtualnych" meczów na 50% (patrz PlayerForm.prior).
    """
    forms: dict[int, PlayerForm] = {}
    rows: list[TrainingRow] = []
    for match in history:
        form1 = forms.setdefault(match.player1_id, PlayerForm(prior=smoothing))
        form2 = forms.setdefault(match.player2_id, PlayerForm(prior=smoothing))
        # cechy liczymy PRZED zapisaniem wyniku tego meczu
        rows.append(
            TrainingRow(
                features=feature_vector(match.rating1_before, match.rating2_before, form1, form2),
                target=set_share(match.p1_sets, match.p2_sets),
            )
        )
        form1.record(match.winner_id == match.player1_id)
        form2.record(match.winner_id == match.player2_id)
    return rows, forms


def with_mirrored(rows: list[TrainingRow]) -> list[TrainingRow]:
    """Dodaje do każdego wiersza jego lustrzane odbicie (zawodnicy zamienieni miejscami).

    Cechy zmieniają znak, a cel staje się 1 - cel. Podwaja to dane i sprawia, że model
    nie faworyzuje zawodnika zapisanego jako pierwszy.
    """
    mirrored = [
        TrainingRow(features=[-x for x in row.features], target=1.0 - row.target) for row in rows
    ]
    return rows + mirrored
