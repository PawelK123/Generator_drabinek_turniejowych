import type { Player, PlayerInput } from '../types/api.ts'
import { apiFetch } from './client.ts'

// Lista zawodników z rankingiem Elo; search szuka po imieniu, nazwisku i klubie.
export function fetchPlayers(search: string): Promise<Player[]> {
  const query = search.trim() ? `?search=${encodeURIComponent(search.trim())}` : ''
  return apiFetch<Player[]>(`/players${query}`)
}

// Dodaje zawodnika; backend zwraca go bez Elo (nowy zawodnik zaczyna od 1000).
export function createPlayer(data: PlayerInput): Promise<unknown> {
  return apiFetch('/players', { method: 'POST', body: JSON.stringify(data) })
}
