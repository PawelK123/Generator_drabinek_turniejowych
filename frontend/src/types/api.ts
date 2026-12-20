// Typy odpowiedzi backendu (odpowiadają schematom Pydantic w backend/app/schemas).

export interface Player {
  id: number
  first_name: string
  last_name: string
  club: string | null
  is_archived: boolean
  created_at: string
  elo: number
  // zmiana Elo w ostatnim turnieju zawodnika; null, gdy nie rozegrał jeszcze żadnego meczu
  elo_change: number | null
}

export interface PlayerInput {
  first_name: string
  last_name: string
  club?: string | null
}

export type TournamentStatus = 'draft' | 'in_progress' | 'finished'

export interface Tournament {
  id: number
  name: string
  sport: string
  status: TournamentStatus
  created_at: string
  stages: Stage[] // format pokazywany na liście turniejów
}

// Etap przy tworzeniu turnieju (na razie: pucharowy albo grupowy).
export interface StageInput {
  type: 'knockout' | 'round_robin'
  sets_to_win: number // mecz do N wygranych setów (2-4)
  groups?: number // tylko system grupowy
  advance?: number // tylko grupy przed pucharem: ilu zawodników awansuje z każdej grupy
}

export interface TournamentInput {
  name: string
  stages: StageInput[]
}

export interface Stage {
  id: number
  position: number
  type: 'knockout' | 'round_robin' | 'swiss'
  sets_to_win: number | null
  sets_per_match: number | null
  points_per_set: number | null
  config: { groups?: number; advance?: number; rounds?: number }
}

// Zawodnik zapisany do turnieju (bez rankingu Elo; ten jest tylko na liście zawodników).
export interface EntryPlayer {
  id: number
  first_name: string
  last_name: string
  club: string | null
  is_archived: boolean
}

export interface TournamentEntry {
  id: number
  seed: number | null
  player: EntryPlayer
}

export interface TournamentDetail extends Tournament {
  entries: TournamentEntry[]
  stages: Stage[]
}

// Jak rozstawić zawodników przy starcie turnieju.
export type SeedingMode = 'elo' | 'random' | 'manual'

// --- mecze, grupy i tabele (widok turnieju po starcie) ---

export interface SetScore {
  set_number: number
  p1_points: number
  p2_points: number
}

export interface Match {
  id: number
  stage_id: number
  group_id: number | null
  round: number
  position: number
  player1_id: number | null // null = miejsce czeka na zwycięzcę poprzedniej rundy
  player2_id: number | null // null = czeka na zwycięzcę albo wolny los
  status: 'scheduled' | 'finished'
  result_type: 'normal' | 'walkover' | 'bye'
  winner_id: number | null
  sets: SetScore[]
  p1_sets: number | null
  p2_sets: number | null
}

export interface Group {
  id: number
  stage_id: number
  name: string
  player_ids: number[]
}

export interface StandingRow {
  place: number
  player_id: number
  played: number
  wins: number
  losses: number
  points: number
  sets_won: number
  sets_lost: number
  set_diff: number
  small_points_for: number
  small_points_against: number
  small_points_diff: number
}

export interface GroupStanding {
  group_id: number
  stage_id: number
  name: string
  rows: StandingRow[]
}

// Wynik meczu wysyłany do serwera: sety w małych punktach albo walkower.
export type ResultInput = { sets: { p1: number; p2: number }[] } | { walkover_winner_id: number }

// Szanse i kursy na mecz; gdy available = false, model nie ma jeszcze dość danych.
export interface Odds {
  match_id: number
  sets_to_win: number
  available: boolean
  matches_used: number
  matches_required: number
  p1_matches_used: number
  p2_matches_used: number
  margin: number
  p1_win_probability: number | null
  p2_win_probability: number | null
  odds_p1: number | null
  odds_p2: number | null
}

// Miejsce w klasyfikacji końcowej; shared = miejsce dzielone z innym zawodnikiem (ex aequo).
export interface FinalStandingRow {
  rank: number
  shared: boolean
  player_id: number
  note: string
  elo_after: number | null // Elo po ostatnim meczu turnieju
  elo_change: number | null // zmiana Elo w tym turnieju
}

// Szanse zawodnika na kolejne rundy turnieju pucharowego; element r to szansa na wygranie meczu rundy r + 1.
export interface ForecastPlayer {
  player_id: number
  round_win_probabilities: number[]
  title_probability: number
}

// Zawodnik z za małą liczbą rozegranych meczów, żeby liczyć prognozę.
export interface ForecastShortage {
  player_id: number
  matches_used: number
}

// Prognoza turnieju pucharowego ze stanu sprzed turnieju (available = false: za mało danych).
export interface Forecast {
  tournament_id: number
  available: boolean
  matches_required: number
  rounds: number
  sets_to_win: number | null
  players: ForecastPlayer[]
  shortages: ForecastShortage[]
}
