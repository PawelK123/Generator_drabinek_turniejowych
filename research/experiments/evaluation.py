"""Porównanie wariantów modelu na historii meczów (czysta logika, bez bazy danych).

Metoda "krok po kroku w czasie" (walk-forward): każdy mecz od MIN_TRAINING_MATCHES wzwyż
przewidujemy modelem nauczonym wyłącznie na meczach wcześniejszych, czyli dokładnie tak, jak
działałby w aplikacji. Jakość mierzymy dwiema miarami (im mniej, tym lepiej):
  * błąd Briera: średni kwadrat różnicy między szansą zawodnika 1 a wynikiem (1 = wygrał, 0 = przegrał);
    dla szans "50/50" w każdym meczu wynosi 0,25,
  * log-loss: średnia z -ln(p), gdzie p to szansa przypisana temu, co się naprawdę stało;
    mocniej karze pewne pomyłki, a dla "50/50" wynosi ln 2 = 0,693.
"""
import math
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
    "log_loss",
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
    log_loss: float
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


def log_loss(predictions: list[Prediction]) -> float:
    """Średnia z -ln(p), gdzie p to szansa przypisana faktycznemu wynikowi (0 = idealnie, 0,693 = rzut monetą)."""
    if not predictions:
        raise ValueError("Brak przewidywań do oceny")
    eps = 1e-15  # zabezpieczenie przed ln(0)
    total = 0.0
    for p in predictions:
        chance = p.probability if p.outcome == 1.0 else 1.0 - p.probability
        total -= math.log(min(max(chance, eps), 1.0))
    return total / len(predictions)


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
    """Błąd Briera i log-loss każdego wariantu na tej samej historii."""
    results = []
    for variant in variants:
        predictions = walk_forward(history, variant, start)
        results.append(
            VariantResult(variant.name, brier_score(predictions), log_loss(predictions), len(predictions))
        )
    return results
