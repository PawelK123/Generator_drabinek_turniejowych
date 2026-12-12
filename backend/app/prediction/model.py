"""Model przewidujący wynik meczu: regresja liniowa na cechach z historii pojedynków.

Model uczymy za każdym razem od nowa na historii użytkownika (przy takiej ilości danych to
ułamek sekundy), więc nie trzeba go nigdzie zapisywać. Wynik modelu to przewidywany udział
setów zawodnika 1, który (domyślnie) traktujemy jako jego szansę na wygraną meczu.
Opcjonalnie można ten udział przeliczyć na szansę wygrania całego meczu (patrz
match_win_probability), bo zawodnik wygrywający 60% setów wygrywa mecz "do 3 setów"
znacznie częściej niż w 60% przypadków.
"""
import math
from dataclasses import dataclass, field

from sklearn.linear_model import LinearRegression, Ridge

from app.prediction.features import (
    FEATURE_NAMES,
    HistoricalMatch,
    PlayerForm,
    TrainingRow,
    feature_vector,
    replay_history,
    with_mirrored,
)
from app.prediction.odds import clip_probability

# Poniżej tylu zakończonych meczów w całej historii nie uczymy modelu (zbyt mało danych, "zimny start").
MIN_TRAINING_MATCHES = 10

# Kursy na mecz podajemy dopiero wtedy, gdy KAŻDY z dwóch zawodników ma w historii co najmniej
# tyle rozegranych meczów (bez walkowerów i wolnych losów). Inaczej o jego sile zdecydowałoby samo Elo.
MIN_PLAYER_MATCHES = 10

# Nachylenie "z teorii Elo": o ile rośnie udział setów zawodnika 1 na każde 400 punktów
# przewagi w rankingu. Wzór Elo daje ok. 0,58 szansy na mecz na każde 400 punktów w okolicy
# remisu, a przeliczenie na mecz do 2-3 wygranych setów wzmacnia przewagę 1,5-1,9 raza,
# więc w skali setów wychodzi ok. 0,3-0,4. Do tej wartości model jest "ściągany".
ELO_PRIOR_SLOPE = 0.35

__all__ = [
    "ELO_PRIOR_SLOPE",
    "MIN_PLAYER_MATCHES",
    "MIN_TRAINING_MATCHES",
    "PRODUCTION_CONFIG",
    "ModelConfig",
    "NotEnoughDataError",
    "TrainedModel",
    "coefficients",
    "fit_regression",
    "matches_played",
    "match_win_probability",
    "pairwise_win_probabilities",
    "predict_win_probability",
    "train",
]


class NotEnoughDataError(Exception):
    """Za mało zakończonych meczów, żeby nauczyć model."""

    def __init__(self, available: int, required: int = MIN_TRAINING_MATCHES):
        super().__init__(f"Za mało meczów do nauki modelu: {available} z {required} wymaganych")
        self.available = available
        self.required = required


@dataclass(frozen=True)
class ModelConfig:
    """Ustawienia modelu: które cechy wykorzystać i czy wygładzać statystyki zawodników."""

    features: tuple[str, ...] = FEATURE_NAMES
    smoothing: float = 0.0
    # Siła "ściągania" wag w stronę teorii Elo (regresja grzbietowa, Ridge). 0 = zwykła
    # regresja liniowa. Im większa wartość, tym mniej model odchyla się od samego Elo,
    # gdy dane (np. mała liczba meczów) nie dają mocnych dowodów.
    shrinkage: float = 0.0

    def __post_init__(self):
        if not self.features:
            raise ValueError("Model potrzebuje co najmniej jednej cechy")
        unknown = [name for name in self.features if name not in FEATURE_NAMES]
        if unknown:
            raise ValueError(f"Nieznane cechy: {', '.join(unknown)}")
        if self.smoothing < 0:
            raise ValueError("Wygładzanie nie może być ujemne")
        if self.shrinkage < 0:
            raise ValueError("Ściąganie do Elo nie może być ujemne")


# Ustawienia używane w aplikacji: Elo, skuteczność i forma z ostatnich 10 meczów, z wygładzeniem
# statystyk i z ściąganiem wag w stronę teorii Elo. Przewidywany udział setów jest przeliczany
# na szansę wygrania meczu (patrz match_win_probability).
PRODUCTION_CONFIG = ModelConfig(smoothing=5.0, shrinkage=10.0)


@dataclass
class TrainedModel:
    regression: LinearRegression | Ridge
    forms: dict[int, PlayerForm]  # aktualna forma zawodników po całej historii
    training_matches: int
    config: ModelConfig = field(default_factory=ModelConfig)


def matches_played(history: list[HistoricalMatch], player_id: int) -> int:
    """Ile meczów z historii rozegrał zawodnik (jako zawodnik 1 albo 2)."""
    return sum(player_id in (m.player1_id, m.player2_id) for m in history)


def _pick(features: list[float], names: tuple[str, ...]) -> list[float]:
    """Wybiera z pełnego wektora cech tylko te, których używa model."""
    return [features[FEATURE_NAMES.index(name)] for name in names]


def fit_regression(rows: list[TrainingRow], config: ModelConfig) -> LinearRegression | Ridge:
    """Uczy regresję na gotowych wierszach (cechy z replay_history, najlepiej razem z odbiciami)."""
    x = [_pick(row.features, config.features) for row in rows]
    y = [row.target for row in rows]
    if config.shrinkage > 0:
        # Ridge karze odchylenie wag od wag "z teorii" (Elo: ELO_PRIOR_SLOPE, reszta: 0).
        # Uczymy się więc tylko tego, co dane mówią ponad teorię, i dodajemy to do wag teorii.
        prior = [ELO_PRIOR_SLOPE if name == "elo_diff" else 0.0 for name in config.features]
        residual = [t - sum(w * v for w, v in zip(prior, xs)) for xs, t in zip(x, y)]
        regression = Ridge(alpha=config.shrinkage)
        regression.fit(x, residual)
        regression.coef_ = regression.coef_ + prior
    else:
        regression = LinearRegression()
        regression.fit(x, y)
    return regression


def train(history: list[HistoricalMatch], config: ModelConfig | None = None) -> TrainedModel:
    """Uczy model na historii (od najstarszego meczu do najnowszego).

    Rzuca NotEnoughDataError, jeśli meczów jest mniej niż MIN_TRAINING_MATCHES.
    """
    config = config or ModelConfig()
    if len(history) < MIN_TRAINING_MATCHES:
        raise NotEnoughDataError(len(history))

    rows, forms = replay_history(history, smoothing=config.smoothing)
    regression = fit_regression(with_mirrored(rows), config)
    return TrainedModel(
        regression=regression, forms=forms, training_matches=len(history), config=config
    )


def match_win_probability(set_share: float, sets_to_win: int) -> float:
    """Szansa wygrania meczu "do N wygranych setów" przy szansie set_share na wygranie seta.

    Zawodnik musi wygrać N setów, zanim rywal wygra N; sumujemy po liczbie przegranych
    setów (rozkład ujemny dwumianowy). Dla N = 1 wynik to po prostu set_share.
    """
    if sets_to_win < 1:
        raise ValueError("Liczba setów do wygrania musi być co najmniej 1")
    q = 1.0 - set_share
    return sum(
        math.comb(sets_to_win - 1 + lost, lost) * set_share**sets_to_win * q**lost
        for lost in range(sets_to_win)
    )


def predict_win_probability(
    model: TrainedModel,
    player1_id: int,
    player2_id: int,
    rating1: float,
    rating2: float,
    sets_to_win: int | None = None,
) -> float:
    """Szansa zawodnika 1 na wygraną z zawodnikiem 2 (0,05 ... 0,95).

    Zawodnik, którego nie ma w historii, ma wartości neutralne (0,5) odsetka wygranych i formy.
    Gdy podano sets_to_win, przewidywany udział setów jest przeliczany na szansę wygrania
    całego meczu do tylu wygranych setów; bez tego traktujemy go wprost jako szansę na mecz.
    """
    prior = model.config.smoothing
    form1 = model.forms.get(player1_id) or PlayerForm(prior=prior)
    form2 = model.forms.get(player2_id) or PlayerForm(prior=prior)
    features = _pick(feature_vector(rating1, rating2, form1, form2), model.config.features)
    probability = clip_probability(float(model.regression.predict([features])[0]))
    if sets_to_win is not None:
        probability = clip_probability(match_win_probability(probability, sets_to_win))
    return probability


def pairwise_win_probabilities(
    model: TrainedModel,
    ratings: dict[int, float],
    sets_to_win: int,
) -> dict[tuple[int, int], float]:
    """Szansa każdego zawodnika na wygraną z każdym innym (jedno wywołanie modelu dla wszystkich par).

    Klucz (a, b) to szansa zawodnika a na wygranie meczu z b. Dla pary bierzemy wynik policzony
    dla (mniejsze id, większe id), a drugą stronę ustawiamy jako 1 - szansa, żeby szanse
    zawsze sumowały się do 1 niezależnie od kolejności zawodników.
    """
    prior = model.config.smoothing
    ids = sorted(ratings)
    pairs = [(a, b) for index, a in enumerate(ids) for b in ids[index + 1 :]]
    if not pairs:
        return {}
    rows = []
    for a, b in pairs:
        form_a = model.forms.get(a) or PlayerForm(prior=prior)
        form_b = model.forms.get(b) or PlayerForm(prior=prior)
        rows.append(_pick(feature_vector(ratings[a], ratings[b], form_a, form_b), model.config.features))
    shares = model.regression.predict(rows)
    result: dict[tuple[int, int], float] = {}
    for (a, b), share in zip(pairs, shares):
        p = clip_probability(match_win_probability(clip_probability(float(share)), sets_to_win))
        result[(a, b)] = p
        result[(b, a)] = 1.0 - p
    return result


def coefficients(model: TrainedModel) -> dict[str, float]:
    """Współczynniki modelu (do opisu w pracy): wyraz wolny i waga każdej użytej cechy."""
    result = {"intercept": float(model.regression.intercept_)}
    result.update(zip(model.config.features, (float(c) for c in model.regression.coef_)))
    return result
