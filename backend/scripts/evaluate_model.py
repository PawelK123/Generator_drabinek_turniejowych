"""Porównanie wariantów modelu kursów (skrypt dla dewelopera, nie część aplikacji).

Dwa tryby (uruchamiaj z folderu backend, z aktywnym venv):

    python -m scripts.evaluate_model              # na meczach z Twojej bazy (wymaga bazy w Dockerze)
    python -m scripts.evaluate_model --simulate 10  # na 10 symulowanych historiach (bez bazy)

Metoda: każdy mecz po 15. jest przewidywany modelem nauczonym tylko na meczach wcześniejszych,
a jakość mierzymy błędem Briera (im mniej, tym lepiej; 0,25 to rzut monetą).

Uwaga o danych symulowanych: siła zawodników jest tam stała, więc "forma" i "odsetek wygranych"
nie mają skąd wziąć dodatkowej informacji ponad Elo. Wynik pokazuje więc, jak warianty radzą sobie
z szumem, a nie czy forma ma znaczenie w prawdziwym sporcie.
"""
import argparse
import random
import statistics

from app.prediction.evaluation import VARIANTS, evaluate
from app.prediction.model import PRODUCTION_CONFIG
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


def _print_table(names: list[str], briers: dict[str, list[float]], note: str) -> None:
    # punkt odniesienia: wariant używany w aplikacji
    baseline = next(v.name for v in VARIANTS if v.config == PRODUCTION_CONFIG and v.to_match)
    print(f"\n{note}\n")
    print(f"{'Wariant':56s} {'Brier':>7s}  {'vs w aplik.':>12s}")
    for name in names:
        mean = statistics.mean(briers[name])
        diffs = [b - c for b, c in zip(briers[name], briers[baseline])]
        print(f"{name:56s} {mean:7.4f}  {statistics.mean(diffs):+12.4f}")
    print("\nMniejszy błąd Briera = lepsze przewidywania. 'vs w aplik.' < 0 znaczy lepiej niż wariant używany w aplikacji.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Porównanie wariantów modelu kursów.")
    parser.add_argument("--simulate", type=int, metavar="N", help="użyj N symulowanych historii")
    parser.add_argument("--matches", type=int, default=200, help="meczów w jednej symulacji")
    args = parser.parse_args()

    names = [v.name for v in VARIANTS]
    briers: dict[str, list[float]] = {name: [] for name in names}

    if args.simulate:
        for seed in range(args.simulate):
            for result in evaluate(simulate_history(seed, matches=args.matches)):
                briers[result.name].append(result.brier)
        note = f"Dane symulowane: {args.simulate} historii po {args.matches} meczów (przewidywane od 16. meczu)."
    else:
        history = _load_database_history()
        if len(history) <= 15:
            raise SystemExit(
                f"W bazie jest {len(history)} zakończonych meczów, za mało do porównania "
                "(potrzeba więcej niż 15). Uruchom najpierw: python -m scripts.seed_demo"
            )
        for result in evaluate(history):
            briers[result.name].append(result.brier)
        note = f"Dane z bazy: {len(history)} meczów (przewidywane od 16. meczu)."

    _print_table(names, briers, note)


if __name__ == "__main__":
    main()
