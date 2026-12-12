import type {
  FinalStandingRow,
  Forecast,
  Group,
  GroupStanding,
  Match,
  Odds,
  ResultInput,
  SeedingMode,
  Tournament,
  TournamentDetail,
  TournamentInput,
} from '../types/api.ts'
import { apiFetch } from './client.ts'

// Turnieje użytkownika, od najnowszego.
export function fetchTournaments(): Promise<Tournament[]> {
  return apiFetch<Tournament[]>('/tournaments')
}

export function createTournament(data: TournamentInput): Promise<Tournament> {
  return apiFetch<Tournament>('/tournaments', { method: 'POST', body: JSON.stringify(data) })
}

export function fetchTournament(id: number): Promise<TournamentDetail> {
  return apiFetch<TournamentDetail>(`/tournaments/${id}`)
}

export function addEntry(tournamentId: number, playerId: number): Promise<unknown> {
  return apiFetch(`/tournaments/${tournamentId}/entries`, {
    method: 'POST',
    body: JSON.stringify({ player_id: playerId }),
  })
}

export function removeEntry(tournamentId: number, playerId: number): Promise<void> {
  return apiFetch<void>(`/tournaments/${tournamentId}/entries/${playerId}`, { method: 'DELETE' })
}

// Ręczne rozstawienie: kolejność listy to numery rozstawienia (pierwszy = nr 1).
export function setSeeds(tournamentId: number, playerIds: number[]): Promise<unknown> {
  return apiFetch(`/tournaments/${tournamentId}/seeds`, {
    method: 'PUT',
    body: JSON.stringify({ player_ids: playerIds }),
  })
}

// Rozstawia zawodników, losuje mecze pierwszego etapu i rozpoczyna turniej.
export function startTournament(tournamentId: number, seeding: SeedingMode): Promise<TournamentDetail> {
  return apiFetch<TournamentDetail>(`/tournaments/${tournamentId}/start`, {
    method: 'POST',
    body: JSON.stringify({ seeding }),
  })
}

// Usuwa szkic turnieju (serwer odrzuci usunięcie rozpoczętego lub zakończonego turnieju).
export function deleteTournament(tournamentId: number): Promise<void> {
  return apiFetch<void>(`/tournaments/${tournamentId}`, { method: 'DELETE' })
}

export function fetchMatches(tournamentId: number): Promise<Match[]> {
  return apiFetch<Match[]>(`/tournaments/${tournamentId}/matches`)
}

export function fetchGroups(tournamentId: number): Promise<Group[]> {
  return apiFetch<Group[]>(`/tournaments/${tournamentId}/groups`)
}

export function fetchStandings(tournamentId: number): Promise<GroupStanding[]> {
  return apiFetch<GroupStanding[]>(`/tournaments/${tournamentId}/standings`)
}

// Zapisuje (albo poprawia) wynik meczu; serwer przesuwa zwycięzcę dalej i przelicza ranking.
export function enterResult(matchId: number, result: ResultInput): Promise<Match> {
  return apiFetch<Match>(`/matches/${matchId}/result`, { method: 'PUT', body: JSON.stringify(result) })
}

// Kursy na mecz, który jeszcze się nie odbył (model uczy się na zakończonych meczach).
export function fetchOdds(matchId: number): Promise<Odds> {
  return apiFetch<Odds>(`/matches/${matchId}/odds`)
}

// Klasyfikacja końcowa zakończonego turnieju (miejsca dzielone oznaczone jako ex aequo).
export function fetchFinalStandings(tournamentId: number): Promise<FinalStandingRow[]> {
  return apiFetch<FinalStandingRow[]>(`/tournaments/${tournamentId}/final-standings`)
}

// Prognoza turnieju pucharowego: szanse zawodników na kolejne rundy i na wygranie turnieju.
export function fetchForecast(tournamentId: number): Promise<Forecast> {
  return apiFetch<Forecast>(`/tournaments/${tournamentId}/forecast`)
}
