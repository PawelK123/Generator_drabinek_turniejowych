"""Wspólne narzędzia testów integracyjnych API.

Testy chodzą na bazie SQLite w pamięci (osobnej dla każdego testu), więc nie
dotykają bazy z Dockera. Kolumny JSONB (PostgreSQL) są w SQLite zamieniane na JSON.
"""
import os

# ustawienia aplikacji wymagają danych bazy; samo połączenie nie jest tu nawiązywane
os.environ.setdefault("POSTGRES_USER", "test")
os.environ.setdefault("POSTGRES_PASSWORD", "test")
os.environ.setdefault("POSTGRES_DB", "test")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


@compiles(JSONB, "sqlite")
def _jsonb_as_json(type_, compiler, **kw):
    return "JSON"


import app.models  # noqa: E402,F401  (rejestruje tabele w Base.metadata)
from app.db.base import Base  # noqa: E402
from app.db.session import get_db  # noqa: E402
from app.main import app  # noqa: E402

KNOCKOUT_BO5 = [{"type": "knockout", "sets_to_win": 3}]


class Api:
    """Cienka nakładka na TestClient: krótkie wywołania z kontrolą kodu odpowiedzi."""

    def __init__(self, client: TestClient):
        self.client = client

    def call(self, method, url, expected, **kwargs):
        response = self.client.request(method, url, **kwargs)
        assert response.status_code == expected, (response.status_code, response.text)
        return response.json() if response.content else None

    @staticmethod
    def sets(*pairs):
        """sets((11, 8), (11, 7)) -> treść wyniku meczu."""
        return {"sets": [{"p1": a, "p2": b} for a, b in pairs]}

    def players(self, count, prefix="Gracz"):
        return [
            self.call(
                "POST", "/players", 201, json={"first_name": f"{prefix}{i}", "last_name": "Test"}
            )["id"]
            for i in range(1, count + 1)
        ]

    def tournament(self, player_ids, stages=None, name="Turniej"):
        body = {"name": name, "stages": stages or KNOCKOUT_BO5}
        tournament_id = self.call("POST", "/tournaments", 201, json=body)["id"]
        for player_id in player_ids:
            self.call(
                "POST", f"/tournaments/{tournament_id}/entries", 201, json={"player_id": player_id}
            )
        return tournament_id

    def start(self, tournament_id, seeding=None, expected=200):
        kwargs = {"json": {"seeding": seeding}} if seeding else {}
        return self.call("POST", f"/tournaments/{tournament_id}/start", expected, **kwargs)

    def get(self, url, expected=200):
        return self.call("GET", url, expected)

    def matches(self, tournament_id):
        return self.get(f"/tournaments/{tournament_id}/matches")

    def bracket(self, tournament_id):
        """Mecze pucharowe pod kluczem (runda, pozycja)."""
        return {(m["round"], m["position"]): m for m in self.matches(tournament_id)}

    def result(self, match_id, body, expected=200):
        return self.call("PUT", f"/matches/{match_id}/result", expected, json=body)

    def elo(self, player_id):
        return self.get(f"/players/{player_id}")["elo"]

    def play_out(self, tournament_id):
        """Rozgrywa wszystkie mecze po kolei (zawsze wygrywa zawodnik 1, 3:0)."""
        for _ in range(10):
            pending = [
                m
                for m in self.matches(tournament_id)
                if m["status"] == "scheduled" and m["player1_id"] and m["player2_id"]
            ]
            if not pending:
                return
            for match in sorted(pending, key=lambda m: (m["round"], m["position"])):
                self.result(match["id"], self.sets((11, 5), (11, 6), (11, 7)))


@pytest.fixture
def api():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False)

    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield Api(TestClient(app))
    app.dependency_overrides.clear()
    engine.dispose()
