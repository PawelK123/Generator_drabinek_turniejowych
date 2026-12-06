"""Dane demonstracyjne (skrypt dla dewelopera, nie część aplikacji).

Tworzy w bazie 12 zawodników i kilka turniejów z symulowanymi wynikami, żeby można było
od razu zobaczyć drabinki, tabele, ranking Elo i kursy bez wpisywania ręcznie kilkudziesięciu meczów.

Uruchomienie (z folderu backend, z aktywnym venv, przy działającej bazie w Dockerze):

    python -m scripts.seed_demo

Skrypt korzysta z prawdziwych endpointów API (w tym samym procesie, bez uruchamiania serwera),
więc Elo i historia rankingów są zapisane dokładnie tak, jak przy ręcznym wpisywaniu wyników.
Niczego nie usuwa: tylko dodaje. Wszystkie turnieje mają w nazwie "[DEMO]", a gdy takie już
istnieją, skrypt kończy się bez zmian (żeby nie dublować danych). Wymaga httpx
(pip install -r requirements-dev.txt).
"""
import argparse
import random
import sys

DEMO_PREFIX = "[DEMO]"
DEFAULT_SEED = 2026
SET_SCALE = 300.0  # im mniejsza liczba, tym bardziej "siła" przesądza o wyniku seta
WALKOVER_CHANCE = 0.04  # co ~25. mecz grupowy kończy się walkowerem

# (imię, nazwisko, klub, ukryta "prawdziwa siła" używana tylko do symulacji)
PLAYERS = [
    ("Adam", "Kowalczyk", "KTS Kraków", 1350),
    ("Bartosz", "Wiśniewski", "KTS Kraków", 1280),
    ("Cezary", "Lewandowski", "UKS Orzeł", 1210),
    ("Dawid", "Zieliński", "UKS Orzeł", 1150),
    ("Emil", "Szymański", "LKS Błyskawica", 1090),
    ("Filip", "Woźniak", "LKS Błyskawica", 1030),
    ("Grzegorz", "Dąbrowski", "KTS Kraków", 970),
    ("Hubert", "Kozłowski", "UKS Orzeł", 910),
    ("Igor", "Jankowski", "LKS Błyskawica", 850),
    ("Jakub", "Mazur", "KTS Kraków", 790),
    ("Karol", "Krawczyk", "UKS Orzeł", 730),
    ("Łukasz", "Piotrowski", "LKS Błyskawica", 670),
]


def simulate_set(rng: random.Random, p1_wins_set_chance: float) -> tuple[int, int]:
    """Losowy, ale poprawny wynik seta w małych punktach (np. 11:7 albo 12:10)."""
    p1_wins = rng.random() < p1_wins_set_chance
    if rng.random() < 0.15:  # gra na przewagi
        high = 12 + rng.randint(0, 2)
        low = high - 2
    else:
        high, low = 11, rng.randint(0, 9)
    return (high, low) if p1_wins else (low, high)


def simulate_match(
    rng: random.Random, skill1: float, skill2: float, sets_to_win: int
) -> list[tuple[int, int]]:
    """Mecz "do N wygranych setów": sety są losowane, aż ktoś wygra N."""
    p_set = 1.0 / (1.0 + 10 ** (-(skill1 - skill2) / SET_SCALE))
    sets: list[tuple[int, int]] = []
    wins1 = wins2 = 0
    while wins1 < sets_to_win and wins2 < sets_to_win:
        a, b = simulate_set(rng, p_set)
        sets.append((a, b))
        if a > b:
            wins1 += 1
        else:
            wins2 += 1
    return sets


class _Seeder:
    def __init__(self, client, rng: random.Random):
        self.client = client
        self.rng = rng
        self.skills: dict[int, float] = {}
        self.finished_matches = 0

    def call(self, method: str, url: str, expected: int, **kwargs):
        response = self.client.request(method, url, **kwargs)
        if response.status_code != expected:
            raise RuntimeError(
                f"{method} {url}: oczekiwano {expected}, otrzymano {response.status_code}: {response.text}"
            )
        return response.json() if response.content else None

    def create_players(self) -> list[int]:
        ids = []
        for first_name, last_name, club, skill in PLAYERS:
            player = self.call(
                "POST",
                "/players",
                201,
                json={"first_name": first_name, "last_name": last_name, "club": club},
            )
            self.skills[player["id"]] = skill
            ids.append(player["id"])
        return ids

    def create_tournament(self, name: str, stages: list[dict], player_ids: list[int]) -> int:
        tournament = self.call(
            "POST", "/tournaments", 201, json={"name": f"{DEMO_PREFIX} {name}", "stages": stages}
        )
        for player_id in player_ids:
            self.call(
                "POST", f"/tournaments/{tournament['id']}/entries", 201, json={"player_id": player_id}
            )
        return tournament["id"]

    def start(self, tournament_id: int) -> None:
        self.call("POST", f"/tournaments/{tournament_id}/start", 200)

    def play(self, tournament_id: int, sets_to_win: int, up_to_round: int | None = None,
             walkovers: bool = False) -> None:
        """Rozgrywa wszystkie gotowe mecze (do wskazanej rundy włącznie)."""
        for _ in range(10):  # kolejne rundy odblokowują się dopiero po wynikach poprzednich
            matches = self.call("GET", f"/tournaments/{tournament_id}/matches", 200)
            pending = [
                m
                for m in matches
                if m["status"] == "scheduled"
                and m["player1_id"]
                and m["player2_id"]
                and (up_to_round is None or m["round"] <= up_to_round)
            ]
            if not pending:
                return
            for match in sorted(pending, key=lambda m: (m["round"], m["position"])):
                p1, p2 = match["player1_id"], match["player2_id"]
                if walkovers and self.rng.random() < WALKOVER_CHANCE:
                    body = {"walkover_winner_id": self.rng.choice([p1, p2])}
                else:
                    sets = simulate_match(self.rng, self.skills[p1], self.skills[p2], sets_to_win)
                    body = {"sets": [{"p1": a, "p2": b} for a, b in sets]}
                    self.finished_matches += 1
                self.call("PUT", f"/matches/{match['id']}/result", 200, json=body)


def run_seed(client, seed: int = DEFAULT_SEED) -> dict:
    """Zapisuje dane demonstracyjne przez API. Zwraca krótkie podsumowanie."""
    seeder = _Seeder(client, random.Random(seed))

    existing = seeder.call("GET", "/tournaments", 200)
    if any(t["name"].startswith(DEMO_PREFIX) for t in existing):
        raise RuntimeError(
            f"W bazie są już turnieje {DEMO_PREFIX}: dane demonstracyjne były już dodane. "
            "Nic nie zmieniono."
        )

    players = seeder.create_players()
    groups = [{"type": "round_robin", "sets_to_win": 3, "groups": 2}]
    cup = [{"type": "knockout", "sets_to_win": 3}]
    short_cup = [{"type": "knockout", "sets_to_win": 2}]

    # 1-2: dwie ligi grupowe (każdy z każdym), po drugiej Elo jest już zróżnicowane
    for name in ("Liga jesienna", "Liga zimowa"):
        tournament = seeder.create_tournament(name, groups, players)
        seeder.start(tournament)
        seeder.play(tournament, sets_to_win=3, walkovers=True)

    # 3: puchar na wszystkich 12 zawodników (rozstawienie według Elo, wolne losy dla najlepszych)
    tournament = seeder.create_tournament("Puchar Mikołajkowy", cup, players)
    seeder.start(tournament)
    seeder.play(tournament, sets_to_win=3)

    # 4: puchar w toku, rozegrana tylko pierwsza runda
    in_progress = seeder.create_tournament("Turniej w toku", short_cup, players[:8])
    seeder.start(in_progress)
    seeder.play(in_progress, sets_to_win=2, up_to_round=1)

    # 5: turniej w przygotowaniu (zawodnicy zapisani, jeszcze nie wystartował)
    seeder.create_tournament("Turniej w przygotowaniu", cup, players[4:12])

    # kursy dla pierwszego jeszcze nierozegranego meczu z obsadzonymi zawodnikami
    matches = seeder.call("GET", f"/tournaments/{in_progress}/matches", 200)
    upcoming = next(
        m for m in matches if m["status"] == "scheduled" and m["player1_id"] and m["player2_id"]
    )
    odds = seeder.call("GET", f"/matches/{upcoming['id']}/odds", 200)
    return {
        "players": len(players),
        "tournaments": 5,
        "finished_matches": seeder.finished_matches,
        "odds_sample": odds,
        "odds_match_id": upcoming["id"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Dane demonstracyjne do aplikacji.")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED,
                        help="ziarno losowości (ta sama liczba daje te same wyniki)")
    args = parser.parse_args()

    try:
        from fastapi.testclient import TestClient
    except ImportError:
        sys.exit("Brak pakietu httpx. Zainstaluj: pip install -r requirements-dev.txt")
    from app.main import app

    try:
        summary = run_seed(TestClient(app), args.seed)
    except RuntimeError as error:
        sys.exit(f"Błąd: {error}")

    odds = summary["odds_sample"]
    print(f"Dodano: {summary['players']} zawodników, {summary['tournaments']} turniejów, "
          f"{summary['finished_matches']} rozegranych meczów.")
    if odds["available"]:
        print(
            f"Przykładowe kursy dla meczu nr {summary['odds_match_id']}: "
            f"{odds['odds_p1']} / {odds['odds_p2']} "
            f"(szansa zawodnika 1: {odds['p1_win_probability']:.0%})"
        )
    print("Gotowe. Sprawdź w /docs: GET /tournaments, GET /players, GET /matches/{id}/odds.")


if __name__ == "__main__":
    main()
