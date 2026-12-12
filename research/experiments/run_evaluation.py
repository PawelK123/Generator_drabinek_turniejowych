"""Porównanie wariantów modelu kursów (eksperyment, nie część aplikacji).

Dwa tryby (uruchamiaj z folderu research, z aktywnym venv):

    python -m experiments.run_evaluation              # na meczach z Twojej bazy (wymaga bazy w Dockerze)
    python -m experiments.run_evaluation --simulate 10  # na 10 symulowanych historiach (bez bazy)

Metoda: każdy mecz po pierwszych MIN_TRAINING_MATCHES jest przewidywany modelem nauczonym tylko na
meczach wcześniejszych. Jakość mierzymy błędem Briera (0,25 to rzut monetą) i log-lossem (0,693 to
rzut monetą); w obu mniej znaczy lepiej.

Uwaga o danych symulowanych: siła zawodników jest tam stała, więc "forma" i "odsetek wygranych"
nie mają skąd wziąć dodatkowej informacji ponad Elo. Wynik pokazuje więc, jak warianty radzą sobie
z szumem, a nie czy forma ma znaczenie w prawdziwym sporcie.
"""
import argparse
import random
import statistics

from experiments.evaluation import VARIANTS, evaluate
from app.prediction.model import MIN_TRAINING_MATCHES, PRODUCTION_CONFIG
from app.prediction.features import HistoricalMatch
from app.tournament_engine.rating import margin_multiplier, update_ratings
from scripts.seed_demo import simulate_match

SETS_TO_WIN = 3


def simulate_history(
    seed: int, matches: int = 200, players: int = 12, skill_step: int = 60
) -> list[HistoricalMatch]:
    """Symulowana historia: stała siła zawodników, losowe pary, Elo liczone jak w aplikacji."""
    rng = random.Random(seed)
    skill = {i: 1350 - i * skill_step for i in range(1, players + 1)}
    elo = {i: 1000.0 for i in skill}
    history = []
    for _ in range(matches):
        a, b = rng.sample(list(skill), 2)
        sets = simulate_match(rng, skill[a], skill[b], SETS_TO_WIN)
        s1 = sum(x > y for x, y in sets)
        s2 = len(sets) - s1
        winner = a if s1 > s2 else b
        history.append(HistoricalMatch(a, b, winner, s1, s2, elo[a], elo[b]))
        elo[a], elo[b] = update_ratings(
            elo[a], elo[b], 1.0 if s1 > s2 else 0.0, margin_multiplier(abs(s1 - s2), SETS_TO_WIN)
        )
    return history


def _load_database_history() -> list[HistoricalMatch]:
    from app.api.deps import TEST_USER_EMAIL
    from app.db.session import SessionLocal
    from app.models import User
    from app.services.odds_service import load_history
    from sqlalchemy import select

    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == TEST_USER_EMAIL))
        return load_history(db, user.id) if user else []


def _print_table(names: list[str], scores: dict[str, dict[str, list[float]]], note: str) -> None:
    """scores[miara][wariant] = lista wyników (po jednym na historię)."""
    # punkt odniesienia: wariant używany w aplikacji
    baseline = next(v.name for v in VARIANTS if v.config == PRODUCTION_CONFIG and v.to_match)
    print(f"\n{note}\n")
    print(f"{'Wariant':56s} {'Brier':>7s} {'vs aplik.':>10s} {'Log-loss':>9s} {'vs aplik.':>10s}")
    for name in names:
        cells = []
        for metric in ("brier", "log_loss"):
            values = scores[metric]
            mean = statistics.mean(values[name])
            diff = statistics.mean(b - c for b, c in zip(values[name], values[baseline]))
            cells.append(f"{mean:9.4f} {diff:+10.4f}")
        print(f"{name:56s} {cells[0]} {cells[1]}")
    print("\nMniej = lepiej. 'vs aplik.' < 0 znaczy lepiej niż wariant używany w aplikacji.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Porównanie wariantów modelu kursów.")
    parser.add_argument("--simulate", type=int, metavar="N", help="użyj N symulowanych historii")
    parser.add_argument("--matches", type=int, default=200, help="meczów w jednej symulacji")
    args = parser.parse_args()

    names = [v.name for v in VARIANTS]
    scores = {metric: {name: [] for name in names} for metric in ("brier", "log_loss")}

    def collect(history: list[HistoricalMatch]) -> None:
        for result in evaluate(history):
            scores["brier"][result.name].append(result.brier)
            scores["log_loss"][result.name].append(result.log_loss)

    if args.simulate:
        for seed in range(args.simulate):
            collect(simulate_history(seed, matches=args.matches))
        note = (
            f"Dane symulowane: {args.simulate} historii po {args.matches} meczów "
            f"(przewidywane od meczu nr {MIN_TRAINING_MATCHES + 1})."
        )
    else:
        history = _load_database_history()
        if len(history) <= MIN_TRAINING_MATCHES:
            raise SystemExit(
                f"W bazie jest {len(history)} zakończonych meczów, za mało do porównania "
                f"(potrzeba więcej niż {MIN_TRAINING_MATCHES}). Uruchom najpierw: python -m scripts.seed_demo"
            )
        collect(history)
        note = f"Dane z bazy: {len(history)} meczów (przewidywane od meczu nr {MIN_TRAINING_MATCHES + 1})."

    _print_table(names, scores, note)


if __name__ == "__main__":
    main()
