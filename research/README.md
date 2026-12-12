# research: eksperymenty z modelem kursów

Ten folder **nie jest częścią aplikacji** (nie trafia do obrazu Dockera). Służy do porównywania
modeli i testów na danych historycznych. Do `backend/app/prediction` przeniesiemy na koniec
tylko wybrany model.

## Uruchamianie (z folderu `research`, z aktywnym venv)

```powershell
pip install -r requirements.txt
python -m pytest                                    # testy ewaluacji
python -m experiments.run_evaluation --simulate 10  # porównanie wariantów na danych symulowanych
python -m experiments.run_evaluation                # na meczach z bazy (wymaga bazy w Dockerze)
```

## Miary jakości (im mniej, tym lepiej)

| Miara | Rzut monetą (50/50) | Co mierzy |
|---|---|---|
| Brier score | 0,25 | średni kwadrat różnicy między szansą a wynikiem |
| Log-loss | 0,693 | średnia z -ln(p), gdzie p to szansa przypisana temu, co się stało; mocno karze pewne pomyłki |

Metoda: walk-forward, czyli każdy mecz przewidujemy modelem nauczonym tylko na meczach
wcześniejszych (tak działa aplikacja).

## Struktura

- `experiments/evaluation.py`: miary, wersje modeli do porównania, walk-forward
- `experiments/run_evaluation.py`: skrypt porównujący warianty
- `tests/`: testy jednostkowe ewaluacji
- `data/`: dane historyczne (duże pliki poza gitem)
- `results/`: tabele i wykresy do pracy

## Plan

1. Pomiar jakości obecnego modelu (log-loss + Brier) ← zrobione
2. Prawdopodobieństwo wygrania całego turnieju (symulacja Monte Carlo)
3. Prawdziwe dane historyczne (np. tenis) i test wsteczny turniejów
4. Porównanie modeli: regresja logistyczna, las losowy, gradient boosting
5. Rozróżnienie amatorów i profesjonalistów
