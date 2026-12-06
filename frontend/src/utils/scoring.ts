// Zasady punktacji w tenisie stołowym po stronie przeglądarki: podpowiadają błędy od razu przy
// wpisywaniu. Serwer i tak sprawdza wynik jeszcze raz (app/tournament_engine/scoring.py).

export const POINTS_TO_WIN_SET = 11

export type ScoreField = number | ''

export interface SetValues {
  p1: ScoreField
  p2: ScoreField
}

// Komunikat o błędzie wyniku seta albo null, gdy wynik jest możliwy.
export function validateSet(a: number, b: number): string | null {
  const high = Math.max(a, b)
  const low = Math.min(a, b)
  if (high === low) return 'Set nie może zakończyć się remisem'
  if (high < POINTS_TO_WIN_SET) return 'Set kończy się, gdy ktoś zdobędzie co najmniej 11 punktów'
  if (high === POINTS_TO_WIN_SET && low > POINTS_TO_WIN_SET - 2) return 'Przy 10:10 gra się do przewagi dwóch punktów (np. 12:10)'
  if (high > POINTS_TO_WIN_SET && high - low !== 2) return 'Po 10:10 set kończy się przewagą dokładnie dwóch punktów'
  return null
}

export interface RowState {
  disabled: boolean // wiersz niedostępny: poprzedni set niekompletny albo mecz już rozstrzygnięty
  error: string | null
}

export interface RaceAnalysis {
  rows: RowState[]
  sets: { p1: number; p2: number }[] // kolejne poprawne sety (do wysłania na serwer)
  p1Sets: number
  p2Sets: number
  winner: 1 | 2 | null // ktoś wygrał już "do N setów"
  valid: boolean // można zapisać: brak błędów i mecz rozstrzygnięty
}

// Analizuje wpisane sety meczu "do N wygranych setów": błędy w wierszach, wynik w setach i zwycięzcę.
export function analyzeRace(values: SetValues[], setsToWin: number): RaceAnalysis {
  const rows: RowState[] = []
  const sets: { p1: number; p2: number }[] = []
  let p1Sets = 0
  let p2Sets = 0
  let winner: 1 | 2 | null = null
  let blocked = false // poprzedni wiersz niekompletny: dalsze są niedostępne
  let hasError = false

  for (const value of values) {
    if (winner !== null || blocked) {
      rows.push({ disabled: true, error: null })
      continue
    }
    const empty1 = value.p1 === ''
    const empty2 = value.p2 === ''
    if (empty1 && empty2) {
      rows.push({ disabled: false, error: null })
      blocked = true
      continue
    }
    if (value.p1 === '' || value.p2 === '') {
      rows.push({ disabled: false, error: 'Uzupełnij punkty obu zawodników' })
      hasError = true
      blocked = true
      continue
    }
    const error = validateSet(value.p1, value.p2)
    rows.push({ disabled: false, error })
    if (error) {
      hasError = true
      blocked = true
      continue
    }
    sets.push({ p1: value.p1, p2: value.p2 })
    if (value.p1 > value.p2) p1Sets++
    else p2Sets++
    if (p1Sets === setsToWin) winner = 1
    else if (p2Sets === setsToWin) winner = 2
  }

  return { rows, sets, p1Sets, p2Sets, winner, valid: !hasError && winner !== null }
}
