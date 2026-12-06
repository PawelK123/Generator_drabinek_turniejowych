"""Porównanie wariantów modelu na historii meczów (czysta logika, bez bazy danych).

Metoda "krok po kroku w czasie" (walk-forward): każdy mecz od MIN_TRAINING_MATCHES wzwyż
przewidujemy modelem nauczonym wyłącznie na meczach wcześniejszych, czyli dokładnie tak, jak
działałby w aplikacji. Jakość mierzymy błędem Briera: średnim kwadratem różnicy między
przewidzianą szansą zawodnika 1 a faktycznym wynikiem (1 = wygrał, 0 = przegrał).
Im mniejszy błąd, tym lepsze przewidywania. Dla szans "50/50" w każdym meczu wynosi 0,25.
"""
from dataclasses import dataclass

from app.prediction.features import HistoricalMatch
from app.prediction.model import (
    MIN_TRAINING_MATCHES,
    PRODUCTION_CONFIG,
    ModelConfig,
    predict_win_probability,
    train,
)
from app.tournament_engine.rating import expected_score

__all__ = [
    "VARIANTS",
    "Prediction",
    "Variant",
    "VariantResult",
    "brier_score",
    "evaluate",
    "walk_forward",
]


@dataclass(frozen=True)
class Variant:
    """Wariant do porównania. config = None oznacza czysty wzór Elo (bez uczenia)."""

    name: str
    config: ModelConfig | None
    to_match: bool = False  # czy przeliczać udział setów na szansę wygrania meczu


@dataclass(frozen=True)
class Prediction:
    probability: float  # przewidziana szansa zawodnika 1
    outcome: float  # 1.0, jeśli wygrał zawodnik 1, inaczej 0.0


@dataclass(frozen=True)
class VariantResult:
    name: str
    brier: float
    predictions: int


VARIANTS = (
    Variant("Elo (wzór, bez uczenia)", None),
    Variant("Regresja: Elo + wygrane + forma (poprzedni model)", ModelConfig()),
    Variant("Regresja: Elo + wygrane + forma, wygładzone", ModelConfig(smoothing=5.0)),
    Variant("Regresja: samo Elo", ModelConfig(features=("elo_diff",))),
    Variant(
        "Regresja: Elo + forma, wygładzone",
        ModelConfig(features=("elo_diff", "form_diff"), smoothing=5.0),
    ),
    Variant("Regresja: Elo + wygrane + forma, przeliczone na mecz", ModelConfig(), to_match=True),
    Variant(
        "Regresja: samo Elo, przeliczone na mecz",
        ModelConfig(features=("elo_diff",)),
        to_match=True,
    ),
    Variant(
        "Regresja ściągana do Elo (siła 100), przeliczona na mecz",
        ModelConfig(smoothing=5.0, shrinkage=100.0),
        to_match=True,
    ),
    Variant(
        "Regresja ściągana do Elo (siła 30), przeliczona na mecz",
        ModelConfig(smoothing=5.0, shrinkage=30.0),
        to_match=True,
    ),
    Variant(
        "Regresja ściągana do Elo, przeliczona na mecz (w aplikacji)",
        PRODUCTION_CONFIG,
        to_match=True,
    ),
)


def brier_score(predictions: list[Prediction]) -> float:
    """Średni kwadrat różnicy między szansą a wynikiem (0 = idealnie, 0,25 = rzut monetą)."""
    if not predictions:
        raise ValueError("Brak przewidywań do oceny")
    return sum((p.probability - p.outcome) ** 2 for p in predictions) / len(predictions)


def walk_forward(
    history: list[HistoricalMatch], variant: Variant, start: int = MIN_TRAINING_MATCHES
) -> list[Prediction]:
    """Przewiduje kolejne mecze, ucząc model tylko na meczach wcześniejszych od przewidywanego."""
    if len(history) <= start:
        raise ValueError(f"Za mało meczów do oceny: {len(history)} (potrzeba więcej niż {start})")

    predictions = []
    for index in range(start, len(history)):
        match = history[index]
        if variant.config is None:
            probability = expected_score(match.rating1_before, match.rating2_before)
        else:
            model = train(history[:index], variant.config)
            # format meczu (do ilu setów) odczytujemy z wyniku; w aplikacji jest znany z góry
            sets_to_win = max(match.p1_sets, match.p2_sets) if variant.to_match else None
            probability = predict_win_probability(
                model,
                match.player1_id,
                match.player2_id,
                match.rating1_before,
                match.rating2_before,
                sets_to_win=sets_to_win,
            )
        outcome = 1.0 if match.winner_id == match.player1_id else 0.0
        predictions.append(Prediction(probability, outcome))
    return predictions


def evaluate(
    history: list[HistoricalMatch],
    variants: tuple[Variant, ...] = VARIANTS,
    start: int = MIN_TRAINING_MATCHES,
) -> list[VariantResult]:
    """Błąd Briera każdego wariantu na tej samej historii."""
    results = []
    for variant in variants:
        predictions = walk_forward(history, variant, start)
        results.append(VariantResult(variant.name, brier_score(predictions), len(predictions)))
    return results
