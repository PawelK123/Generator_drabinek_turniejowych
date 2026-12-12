"""Eksperymenty z modelem kursów (poza aplikacją).

Pakiet dodaje folder backend do ścieżki importów, żeby eksperymenty mogły używać modelu z
aplikacji (app.prediction) jako punktu odniesienia bez kopiowania kodu.
"""
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2] / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))
