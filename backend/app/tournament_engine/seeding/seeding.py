"""Rozstawienie zawodników (czysta logika, bez bazy danych)."""
import random
from typing import Literal

SeedingMode = Literal["elo", "random", "manual"]

# ranking zawodnika, który nie rozegrał jeszcze żadnego meczu
DEFAULT_ELO = 1000.0


def order_players(
    player_ids: list[int],
    mode: SeedingMode,
    ratings: dict[int, float] | None = None,
    manual_seeds: dict[int, int] | None = None,
    rng: random.Random | None = None,
) -> list[int]:
    """Zwraca id zawodników w kolejności rozstawienia: pierwszy ma rozstawienie nr 1.

    - "elo": od najwyższego rankingu; zawodnicy z równym rankingiem są losowani
    - "random": całkowicie losowo
    - "manual": według podanych numerów (muszą być ustawione dla wszystkich)
    """
    rng = rng or random.Random()
    ids = list(player_ids)

    if mode == "manual":
        seeds = manual_seeds or {}
        missing = [pid for pid in ids if seeds.get(pid) is None]
        if missing:
            raise ValueError("Rozstawienie ręczne wymaga ustawienia numerów dla wszystkich zawodników")
        values = [seeds[pid] for pid in ids]
        if len(set(values)) != len(values):
            raise ValueError("Numery rozstawienia nie mogą się powtarzać")
        return sorted(ids, key=lambda pid: seeds[pid])

    rng.shuffle(ids)  # losowa kolejność; przy "elo" rozstrzyga remisy rankingu
    if mode == "elo":
        ratings = ratings or {}
        ids.sort(key=lambda pid: ratings.get(pid, DEFAULT_ELO), reverse=True)  # sort jest stabilny
    elif mode != "random":
        raise ValueError(f"Nieznany sposób rozstawienia: {mode}")
    return ids
