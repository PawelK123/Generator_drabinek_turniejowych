import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { enterResult, fetchFinalStandings, fetchForecast, fetchGroups, fetchOdds, fetchMatches, fetchStandings } from '../api/tournaments.ts'
import type { ResultInput } from '../types/api.ts'

// Mecze, grupy i tabele istnieją dopiero po starcie turnieju, dlatego pobieramy je tylko wtedy.
export function useMatches(tournamentId: number, enabled: boolean) {
  return useQuery({
    queryKey: ['tournament', tournamentId, 'matches'],
    queryFn: () => fetchMatches(tournamentId),
    enabled: enabled && Number.isInteger(tournamentId),
  })
}

export function useGroups(tournamentId: number, enabled: boolean) {
  return useQuery({
    queryKey: ['tournament', tournamentId, 'groups'],
    queryFn: () => fetchGroups(tournamentId),
    enabled: enabled && Number.isInteger(tournamentId),
  })
}

export function useStandings(tournamentId: number, enabled: boolean) {
  return useQuery({
    queryKey: ['tournament', tournamentId, 'standings'],
    queryFn: () => fetchStandings(tournamentId),
    enabled: enabled && Number.isInteger(tournamentId),
  })
}

// Zapis wyniku zmienia mecze, tabele, status turnieju i ranking Elo zawodników, więc odświeżamy wszystko.
export function useEnterResult(tournamentId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ matchId, result }: { matchId: number; result: ResultInput }) => enterResult(matchId, result),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tournament', tournamentId] })
      queryClient.invalidateQueries({ queryKey: ['tournaments'] })
      queryClient.invalidateQueries({ queryKey: ['players'] })
      queryClient.invalidateQueries({ queryKey: ['odds'] }) // wynik zmienia Elo i dane modelu, więc kursy też
    },
  })
}

// Kursy na jeden mecz. Pobieramy tylko dla meczów, które można jeszcze rozegrać.
export function useMatchOdds(matchId: number, enabled: boolean) {
  return useQuery({
    queryKey: ['odds', matchId],
    queryFn: () => fetchOdds(matchId),
    enabled,
    staleTime: 5 * 60 * 1000,
    retry: false, // 409 (np. mecz już rozegrany) nie przejdzie po ponowieniu
  })
}

// Klasyfikacja końcowa istnieje dopiero po zakończeniu turnieju.
export function useFinalStandings(tournamentId: number, enabled: boolean) {
  return useQuery({
    queryKey: ['tournament', tournamentId, 'final-standings'],
    queryFn: () => fetchFinalStandings(tournamentId),
    enabled: enabled && Number.isInteger(tournamentId),
  })
}

// Prognoza liczona ze stanu sprzed turnieju, więc po wpisaniu wyniku się nie zmienia (nie trzeba jej odświeżać).
export function useForecast(tournamentId: number, enabled: boolean) {
  return useQuery({
    queryKey: ['forecast', tournamentId],
    queryFn: () => fetchForecast(tournamentId),
    enabled: enabled && Number.isInteger(tournamentId),
    staleTime: 5 * 60 * 1000,
    retry: false,
  })
}
